"""Thin GitHub REST client: conditional requests, poll intervals, rate limits."""

from __future__ import annotations

import logging
import re
import time
from dataclasses import dataclass, field
from typing import Any
from urllib.parse import urlsplit

import requests

from gitrecon.config import Config, owner_key

log = logging.getLogger(__name__)


SECONDARY_RETRIES = 3
SECONDARY_WAIT = 60  # seconds, when GitHub sends no Retry-After


def _forbids_classic_token(r: requests.Response) -> bool:
    try:
        message = (r.json() or {}).get("message", "")
    except ValueError:
        return False
    return "forbids access via a personal access token (classic)" in message


def _owner_in(r: requests.Response) -> str | None:
    """The organization named in GitHub's refusal: `The-Apokryf` forbids access via ..."""
    try:
        match = re.match(r"`([^`]+)` forbids access", (r.json() or {}).get("message", ""))
    except ValueError:
        return None
    return match.group(1) if match else None


def _owner_of(path: str) -> str | None:
    """Whom an API path is about: ``/repos/{owner}/...``, ``/orgs/{owner}...``, ``/users/{owner}...``."""
    match = re.match(r"/(?:repos|orgs|users)/([^/?]+)", path)
    return match.group(1) if match else None


def _is_secondary_limit(r: requests.Response) -> bool:
    if "Retry-After" in r.headers:
        return True
    try:
        message = (r.json() or {}).get("message", "")
    except ValueError:
        return False
    return "secondary rate limit" in message.lower() or "abuse" in message.lower()


@dataclass
class Response:
    status: int
    data: Any
    etag: str | None
    poll_interval: int | None
    next_url: str | None
    links: dict[str, dict[str, str]] | None = None

    @property
    def not_modified(self) -> bool:
        return self.status == 304


@dataclass
class RateLimit:
    limit: int | None = None
    remaining: int | None = None
    reset: int | None = None  # unix time

    def update(self, headers: Any) -> None:
        for attr, header in (
            ("limit", "X-RateLimit-Limit"),
            ("remaining", "X-RateLimit-Remaining"),
            ("reset", "X-RateLimit-Reset"),
        ):
            if header in headers:
                setattr(self, attr, int(headers[header]))

    def seconds_to_reset(self) -> float:
        return max(0.0, (self.reset or 0) - time.time())


@dataclass
class GitHubClient:
    config: Config = field(default_factory=Config)
    wait_on_limit: bool = True
    anonymous_fallbacks: int = (
        0  # requests repeated without the token (orgs refusing classic tokens)
    )
    refusing_owners: set[str] = field(default_factory=set)  # organizations that refused the token
    refused_tokens: set[str] = field(default_factory=set)  # owners whose own token GitHub refused
    rate: RateLimit = field(default_factory=RateLimit)
    session: requests.Session = field(default_factory=lambda: requests.Session())

    def __post_init__(self) -> None:
        self.session.headers.update(
            {
                "Accept": "application/vnd.github+json",
                "X-GitHub-Api-Version": "2022-11-28",
                "User-Agent": self.config.user_agent,
            }
        )
        if self.config.github_token:
            self.session.headers["Authorization"] = f"Bearer {self.config.github_token}"

    def get(
        self,
        path_or_url: str,
        params: dict[str, Any] | None = None,
        etag: str | None = None,
        accept: str | None = None,
        owner: str | None = None,
    ) -> Response:
        """One request. ``owner``: whom it is about, when the address does not say (later pages of a listing)."""
        url = path_or_url if path_or_url.startswith("http") else self.config.api_url + path_or_url
        headers = {"If-None-Match": etag} if etag else {}
        if accept:
            headers["Accept"] = accept
        owner_token = self._owner_token(url, owner)
        if owner_token:
            headers["Authorization"] = f"Bearer {owner_token}"
        secondary_retries = 0
        while True:
            r = self.session.get(url, params=params, headers=headers, timeout=60)
            self.rate.update(r.headers)
            if r.status_code in (403, 429) and self.rate.remaining == 0:
                wait = self.rate.seconds_to_reset() + 1
                if not self.wait_on_limit:
                    raise RuntimeError(f"GitHub rate limit exhausted, resets in {wait:.0f}s")
                log.warning("rate limit exhausted, sleeping %.0fs", wait)
                time.sleep(wait)
                continue
            if (
                r.status_code in (403, 429)
                and secondary_retries < SECONDARY_RETRIES
                and _is_secondary_limit(r)
            ):
                # too many requests too fast: GitHub asks to wait (Retry-After) even with quota left
                secondary_retries += 1
                wait = float(r.headers.get("Retry-After") or SECONDARY_WAIT)
                if not self.wait_on_limit:
                    raise RuntimeError(f"GitHub secondary rate limit, retry in {wait:.0f}s")
                log.warning(
                    "secondary rate limit, sleeping %.0fs (attempt %d)", wait, secondary_retries
                )
                time.sleep(wait)
                continue
            if owner_token and r.status_code in (401, 403):
                self._owner_token_refused(owner or _owner_of(urlsplit(url).path), r.status_code)
                owner_token = None
                del headers["Authorization"]  # the session's general token serves again
                continue
            if (
                r.status_code == 403
                and "Authorization" not in headers
                and _forbids_classic_token(r)
            ):
                # an organization that refuses classic tokens still shows its public data anonymously
                owner = _owner_in(r) or url.split("?")[0]
                if owner not in self.refusing_owners:  # say it once per organization, not per page
                    self.refusing_owners.add(owner)
                    log.warning(
                        "%s refuses classic tokens: its public data is read without the token "
                        "(private data needs a fine-grained token or a GitHub/OAuth App)",
                        owner,
                    )
                headers["Authorization"] = None  # None drops the session's header for this request
                self.anonymous_fallbacks += 1
                continue
            if r.status_code != 304:
                r.raise_for_status()
            return Response(
                status=r.status_code,
                data=r.json() if r.status_code != 304 and r.content else None,
                etag=r.headers.get("ETag"),
                poll_interval=int(r.headers["X-Poll-Interval"])
                if "X-Poll-Interval" in r.headers
                else None,
                next_url=r.links.get("next", {}).get("url"),
                links=dict(r.links),
            )

    def _owner_token(self, url: str, owner: str | None) -> str | None:
        """The token of the owner a request is about - for the API's own address only, and not once refused."""
        parts, api = urlsplit(url), urlsplit(self.config.api_url)
        if (parts.scheme, parts.netloc) != (api.scheme, api.netloc):
            return None
        owner = owner or _owner_of(parts.path.removeprefix(api.path))
        return (
            None
            if owner is None or owner_key(owner) in self.refused_tokens
            else self.config.token_for(owner)
        )

    def _owner_token_refused(self, owner: str, status: int) -> None:
        self.refused_tokens.add(owner_key(owner))
        log.warning(
            "the token of %s was refused (HTTP %d): the general one is used instead", owner, status
        )

    def graphql(
        self,
        query: str,
        variables: dict[str, Any] | None = None,
        partial: bool = False,
        owner: str | None = None,
    ) -> dict[str, Any]:
        """Run a GraphQL query (needs a token); returns ``data``, raises on errors.

        ``owner``: whom the query is about - that owner's token is used when there is one.

        GraphQL can answer partly: some nodes refused (``null``) with ``errors`` beside the
        rest of the data. ``partial=True`` keeps that data and only logs the errors; it still
        raises when nothing came back at all.
        """
        url = f"{self.config.api_url}/graphql"
        owner_token = self._owner_token(url, owner)
        if not (self.config.github_token or owner_token):
            raise RuntimeError(
                "GitHub GraphQL needs a token (GITHUB_TOKEN, GH_TOKEN or `gh auth login`)"
            )
        body = {"query": query, "variables": variables or {}}
        headers = {"Authorization": f"Bearer {owner_token}"} if owner_token else {}
        r = self.session.post(url, json=body, headers=headers, timeout=60)
        if owner_token and r.status_code in (401, 403) and self.config.github_token:
            self._owner_token_refused(owner, r.status_code)
            r = self.session.post(url, json=body, headers={}, timeout=60)
        self.rate.update(r.headers)
        r.raise_for_status()
        body = r.json()
        if body.get("errors"):
            messages = sorted({e.get("message", str(e)) for e in body["errors"]})
            if not partial or not body.get("data"):
                raise RuntimeError("; ".join(messages))
            # expected with partial=True (the caller deals with the gaps): not worth a warning
            log.info(
                "GraphQL answered partly (%d refused): %s", len(body["errors"]), "; ".join(messages)
            )
        return body["data"]

    def count(self, path: str) -> int:
        """How many items a listing has.

        One request when GitHub sends ``rel="last"`` (``per_page=1``: the last page number is
        the count). Some listings - gist commits - only send ``rel="next"``; those are paged
        through 100 at a time instead.
        """
        response = self.get(path, params={"per_page": 1})
        links = response.links or {}
        if match := re.search(r"[?&]page=(\d+)", links.get("last", {}).get("url", "")):
            return int(match.group(1))
        if "next" not in links:
            return len(response.data or [])
        return sum(1 for _ in self.paginate(path, max_pages=10**6))

    def paginate(
        self,
        path: str,
        params: dict[str, Any] | None = None,
        max_pages: int = 10,
        accept: str | None = None,
    ):
        """Yield items across ``Link: rel=next`` pages."""
        params = {"per_page": 100, **(params or {})}
        url: str | None = path
        owner = _owner_of(
            path
        )  # later pages are addressed by number (/organizations/1/repos), not by name
        for _ in range(max_pages):
            if not url:
                return
            response = self.get(url, params=params, accept=accept, owner=owner)
            params = None  # next_url already carries the query
            yield from response.data or []
            url = response.next_url
