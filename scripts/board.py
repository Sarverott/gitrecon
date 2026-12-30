#!/usr/bin/env python3
"""The project board and the milestones on GitHub, kept in step with the plan in docs/devlog.

    python3 scripts/board.py plan     what the plan says, as JSON (offline)
    python3 scripts/board.py sync     make GitHub say the same (gh, with the `project` scope)

One direction only: TODO.md (phases and their items) and ROADMAP.md (seasons, releases) -> GitHub.

- **step** = a commit: the board counts those of the pull requests attached to an issue
- **phase** = one way through the craft loop: a section of TODO.md, a milestone, a value of `Phase`
- **season** = a major version: a section of ROADMAP.md, a value of `Season`

An item with an issue ("(#12)") is that issue; one without is a draft on the board until its issue is opened.
Nothing is ever removed from the board, and items put there by hand are left alone.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DEVLOG = ROOT / "docs" / "devlog"
OWNER, REPO, TITLE = "Sarverott", "gitrecon", "gitrecon devlog"
ABOUT = "Steps are commits, phases travel the craft loop, seasons are major versions."
README = "Made from [docs/devlog](https://github.com/Sarverott/gitrecon/tree/development/docs/devlog) by `task board:sync`."
VIEWS = {"Plan": "TABLE_LAYOUT", "Board": "BOARD_LAYOUT", "Timeline": "ROADMAP_LAYOUT"}
COLORS = ("GREEN", "BLUE", "PURPLE", "ORANGE", "PINK", "YELLOW", "RED", "GRAY")


# --- the plan ---------------------------------------------------------------------------------


def read_plan(todo: str, roadmap: str) -> list[dict[str, Any]]:
    """Phases in order, each with its season, its release (or None) and its items."""
    seasons, releases = {}, {}
    for season, body in _sections(roadmap, r"^## Season (\d+).*$"):
        for number, released in re.findall(r"^\| (\d+) \|.*\| *([^|]*?) *\|$", body, re.M):
            seasons[number] = int(season)
            releases[number] = released if re.fullmatch(r"v\d+\.\d+\.\d+", released) else None
    phases = []
    for heading, body in _sections(todo, r"^## Phase (\d+: .+)$"):
        number, name = heading.split(": ", 1)
        items = []
        for done, text in re.findall(r"^- \[([ x])\] (.+)$", body, re.M):
            issues = [int(n) for n in re.findall(r"#(\d+)", text)]
            items.append({"title": text, "issues": issues, "done": done == "x"})
        phases.append(
            {
                "number": int(number),
                "title": f"Phase {number}: {name}",
                "season": f"Season {seasons[number]}",
                "released": releases[number],
                "items": items,
            }
        )
    return phases


def _sections(text: str, heading: str) -> list[tuple[str, str]]:
    """(what the heading's group matched, the text up to the next heading of the same level)."""
    found = []
    for match in re.finditer(heading, text, re.M):
        rest = text[match.end() :]
        end = re.search(r"^## ", rest, re.M)
        found.append((match[1], rest[: end.start()] if end else rest))
    return found


def status_of(issue: dict[str, Any]) -> str:
    if issue["state"] == "CLOSED":
        return "Done"
    return "In Progress" if any(p["state"] != "CLOSED" for p in issue["pulls"]) else "Todo"


def values_of(issue: dict[str, Any], phase: dict[str, Any]) -> dict[str, Any]:
    """What the board shows of an issue, by field."""
    return {
        "Status": status_of(issue),
        "Phase": phase["title"],
        "Season": phase["season"],
        "Steps": sum(p["commits"] for p in issue["pulls"] if p["state"] != "CLOSED") or None,
        "Started": issue["createdAt"][:10],
        "Finished": (issue["closedAt"] or "")[:10] or None,
    }


# --- GitHub -----------------------------------------------------------------------------------


def gh(*args: str) -> str:
    done = subprocess.run(["gh", *args], text=True, capture_output=True, check=False)
    if done.returncode:
        raise SystemExit(f"gh {' '.join(args[:3])}: {done.stderr.strip() or done.stdout.strip()}")
    return done.stdout


def graphql(query: str, **variables: Any) -> dict[str, Any]:
    body = json.dumps({"query": query, "variables": variables})
    done = subprocess.run(
        ["gh", "api", "graphql", "--input", "-"],
        input=body,
        text=True,
        capture_output=True,
        check=False,
    )
    answer = json.loads(done.stdout or "{}")
    if done.returncode or answer.get("errors"):
        raise SystemExit(f"GitHub refused: {answer.get('errors') or done.stderr.strip()}")
    return answer["data"]


def read_issues(numbers: list[int]) -> dict[int, dict[str, Any]]:
    parts = """id number state createdAt closedAt milestone { title }
      closedByPullRequestsReferences(first: 20, includeClosedPrs: true) {
        nodes { state commits { totalCount } } }"""
    each = " ".join(f"i{n}: issue(number: {n}) {{ {parts} }}" for n in numbers)
    query = f"query($o: String!, $r: String!) {{ repository(owner: $o, name: $r) {{ {each} }} }}"
    found = {}
    for issue in graphql(query, o=OWNER, r=REPO)["repository"].values():
        nodes = issue.pop("closedByPullRequestsReferences")["nodes"]
        issue["pulls"] = [
            {"state": p["state"], "commits": p["commits"]["totalCount"]} for p in nodes
        ]
        found[issue["number"]] = issue
    return found


def sync_milestones(plan: list[dict[str, Any]], issues: dict[int, dict[str, Any]]) -> None:
    base = f"repos/{OWNER}/{REPO}"
    pages = json.loads(
        gh("api", f"{base}/milestones?state=all&per_page=100", "--paginate", "--slurp")
    )
    known = {m["title"]: m for page in pages for m in page}
    for phase in plan:
        title, released = phase["title"], phase["released"]
        about = f"{phase['season']}. " + (
            f"Released as {released}." if released else "Not released yet."
        )
        state = "closed" if released else "open"
        wanted = {"title": title, "description": about, "state": state}
        have = known.get(title)
        fields = [arg for key, value in wanted.items() for arg in ("-f", f"{key}={value}")]
        if have is None:
            have = json.loads(gh("api", f"{base}/milestones", *fields))
            print(f"milestone made: {title}")
        elif any(have[key] != value for key, value in wanted.items()):
            gh("api", "-X", "PATCH", f"{base}/milestones/{have['number']}", *fields)
            print(f"milestone updated: {title}")
        for number in (n for item in phase["items"] for n in item["issues"]):
            if (issues[number]["milestone"] or {}).get("title") != title:
                gh(
                    "api",
                    "-X",
                    "PATCH",
                    f"{base}/issues/{number}",
                    "-F",
                    f"milestone={have['number']}",
                )


FIELDS = """fields(first: 50) { nodes {
  ... on ProjectV2Field { id name dataType }
  ... on ProjectV2SingleSelectField { id name dataType options { id name color description } } } }
  views(first: 50) { nodes { id name layout } }"""


def find_project() -> dict[str, Any]:
    query = """query($o: String!) { user(login: $o) { id
      projectsV2(first: 100) { nodes { id number title url closed %s } } } }"""
    user = graphql(query % FIELDS, o=OWNER)["user"]
    for project in user["projectsV2"]["nodes"]:
        if project["title"] == TITLE and not project["closed"]:
            return project
    made = graphql(
        "mutation($o: ID!, $t: String!) { createProjectV2(input: {ownerId: $o, title: $t}) { projectV2 { id } } }",
        o=user["id"],
        t=TITLE,
    )["createProjectV2"]["projectV2"]["id"]
    repo = graphql(
        "query($o: String!, $r: String!) { repository(owner: $o, name: $r) { id } }",
        o=OWNER,
        r=REPO,
    )["repository"]["id"]
    graphql(
        """mutation($p: ID!, $r: ID!, $d: String!, $m: String!) {
          updateProjectV2(input: {projectId: $p, shortDescription: $d, readme: $m}) { clientMutationId }
          linkProjectV2ToRepository(input: {projectId: $p, repositoryId: $r}) { clientMutationId } }""",
        p=made,
        r=repo,
        d=ABOUT,
        m=README,
    )
    print(f"board made: {TITLE}")
    return find_project()


def sync_fields(project: dict[str, Any], plan: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    """Fields by name; missing ones and missing choices are added, existing choices keep their ids."""
    have = {f["name"]: f for f in project["fields"]["nodes"] if f}
    choices = {
        "Phase": [p["title"] for p in plan],
        "Season": list(dict.fromkeys(p["season"] for p in plan)),
    }
    changed = False
    for name, wanted in choices.items():
        old = have.get(name, {}).get("options", [])
        new = [w for w in wanted if w not in {o["name"] for o in old}]
        if not new:
            continue
        options = old + [
            {"name": w, "color": COLORS[(len(old) + i) % len(COLORS)], "description": ""}
            for i, w in enumerate(new)
        ]
        if name in have:
            graphql(
                """mutation($f: ID!, $o: [ProjectV2SingleSelectFieldOptionInput!]) {
                  updateProjectV2Field(input: {fieldId: $f, singleSelectOptions: $o}) { clientMutationId } }""",
                f=have[name]["id"],
                o=options,
            )
        else:
            _new_field(project["id"], name, "SINGLE_SELECT", options)
        changed = True
    for name, kind in {"Steps": "NUMBER", "Started": "DATE", "Finished": "DATE"}.items():
        if name not in have:
            _new_field(project["id"], name, kind)
            changed = True
    views = {v["name"] for v in project["views"]["nodes"]}
    for name, layout in VIEWS.items():
        if name not in views:
            graphql(
                """mutation($p: ID!, $n: String!, $l: ProjectV2ViewLayout!) {
                  createProjectV2View(input: {projectId: $p, name: $n, layout: $l}) { clientMutationId } }""",
                p=project["id"],
                n=name,
                l=layout,
            )
    fresh = find_project() if changed else project
    return {f["name"]: f for f in fresh["fields"]["nodes"] if f}


def _new_field(project: str, name: str, kind: str, options: list | None = None) -> None:
    graphql(
        """mutation($p: ID!, $n: String!, $k: ProjectV2CustomFieldType!, $o: [ProjectV2SingleSelectFieldOptionInput!]) {
          createProjectV2Field(input: {projectId: $p, name: $n, dataType: $k, singleSelectOptions: $o}) {
            clientMutationId } }""",
        p=project,
        n=name,
        k=kind,
        o=options,
    )


def read_items(project: str) -> list[dict[str, Any]]:
    query = """query($p: ID!, $after: String) { node(id: $p) { ... on ProjectV2 {
      items(first: 100, after: $after) { pageInfo { hasNextPage endCursor } nodes { id
        content { __typename ... on Issue { number repository { nameWithOwner } } ... on DraftIssue { title } }
        fieldValues(first: 30) { nodes {
          ... on ProjectV2ItemFieldSingleSelectValue { name field { ... on ProjectV2SingleSelectField { name } } }
          ... on ProjectV2ItemFieldNumberValue { number field { ... on ProjectV2Field { name } } }
          ... on ProjectV2ItemFieldDateValue { date field { ... on ProjectV2Field { name } } } } } } } } } }"""
    found, after = [], None
    while True:
        page = graphql(query, p=project, after=after)["node"]["items"]
        for node in page["nodes"]:
            values = {
                v["field"]["name"]: v.get("name", v.get("number", v.get("date")))
                for v in node["fieldValues"]["nodes"]
                if v.get("field")
            }
            found.append({"id": node["id"], "content": node["content"] or {}, "values": values})
        if not page["pageInfo"]["hasNextPage"]:
            return found
        after = page["pageInfo"]["endCursor"]


def changes_of(
    project: str, item: dict[str, Any], values: dict[str, Any], fields: dict[str, Any]
) -> list[tuple[str, dict[str, Any]]]:
    """(mutation, its input) for every value that differs; a value that is None now is cleared."""
    found = []
    for name, value in values.items():
        if item["values"].get(name) == value:
            continue
        field = fields[name]
        target = {"projectId": project, "itemId": item["id"], "fieldId": field["id"]}
        if value is None:
            found.append(("clearProjectV2ItemFieldValue", target))
            continue
        if "options" in field:
            new = {
                "singleSelectOptionId": next(
                    o["id"] for o in field["options"] if o["name"] == value
                )
            }
        else:
            new = {"number" if field["dataType"] == "NUMBER" else "date": value}
        found.append(("updateProjectV2ItemFieldValue", target | {"value": new}))
    return found


def write(changes: list[tuple[str, dict[str, Any]]], at_once: int = 25) -> None:
    """Many changes in one request: one by one they take a second each."""
    for start in range(0, len(changes), at_once):
        batch = changes[start : start + at_once]
        head = ", ".join(
            f"$i{n}: {name[0].upper()}{name[1:]}Input!" for n, (name, _) in enumerate(batch)
        )
        body = " ".join(
            f"c{n}: {name}(input: $i{n}) {{ clientMutationId }}"
            for n, (name, _) in enumerate(batch)
        )
        graphql(f"mutation({head}) {{ {body} }}", **{f"i{n}": v for n, (_, v) in enumerate(batch)})


def sync(plan: list[dict[str, Any]]) -> None:
    issues = read_issues([n for p in plan for item in p["items"] for n in item["issues"]])
    sync_milestones(plan, issues)
    project = find_project()
    fields = sync_fields(project, plan)
    here = f"{OWNER}/{REPO}"
    items = {}
    for item in read_items(project["id"]):
        content = item["content"]
        if content.get("number") and content["repository"]["nameWithOwner"] == here:
            items[content["number"]] = item
        elif content.get("__typename") == "DraftIssue":
            items[content["title"]] = item
    changes, added, planned = [], 0, set()
    for phase in plan:
        for entry in phase["items"]:
            for key in entry["issues"] or [entry["title"]]:
                planned.add(key)
                if key not in items:
                    items[key] = {"id": add_item(project["id"], key, issues), "values": {}}
                    added += 1
                if key in issues:
                    values = values_of(issues[key], phase)
                else:
                    status = "Done" if entry["done"] else "Todo"
                    values = {"Status": status, "Phase": phase["title"], "Season": phase["season"]}
                changes += changes_of(project["id"], items[key], values, fields)
    write(changes)
    print(
        f"{len(items)} items on the board, {added} new, {len(changes)} values written: {project['url']}"
    )
    for draft in (key for key in items if isinstance(key, str) and key not in planned):
        print(f"a draft that is not in TODO.md (any more), yours to remove: {draft}")


def add_item(project: str, key: int | str, issues: dict[int, dict[str, Any]]) -> str:
    """The id of the new item: an issue by its number, a draft by its title."""
    if key in issues:
        return graphql(
            """mutation($p: ID!, $c: ID!) {
              addProjectV2ItemById(input: {projectId: $p, contentId: $c}) { item { id } } }""",
            p=project,
            c=issues[key]["id"],
        )["addProjectV2ItemById"]["item"]["id"]
    return graphql(
        """mutation($p: ID!, $t: String!) {
          addProjectV2DraftIssue(input: {projectId: $p, title: $t}) { projectItem { id } } }""",
        p=project,
        t=key,
    )["addProjectV2DraftIssue"]["projectItem"]["id"]


def main(args: list[str]) -> int:
    texts = [(DEVLOG / name).read_text(encoding="utf-8") for name in ("TODO.md", "ROADMAP.md")]
    match args:
        case ["plan"]:
            print(json.dumps(read_plan(*texts), indent=2, ensure_ascii=False))
        case ["sync"]:
            sync(read_plan(*texts))
        case _:
            print(__doc__, file=sys.stderr)
            return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
