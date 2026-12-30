"""The Security tab in numbers, for a public pull request: how many alerts are open, never what they say.

What an alert describes is not public until it is solved, so only counts by severity and a link are written.
Alerts of secret scanning are not read at all.
"""

import json
import subprocess
from collections import Counter

SOURCES = {
    "Dependencies": ("dependabot/alerts", lambda alert: alert["security_advisory"]["severity"]),
    "Code": (
        "code-scanning/alerts",
        lambda alert: alert["rule"].get("security_severity_level") or "other",
    ),
}
SEVERITIES = ("critical", "high", "medium", "low", "other")


def alerts(repo, path):
    """The open alerts of one kind, or None when this token may not read them."""
    done = subprocess.run(
        ["gh", "api", "--paginate", "--slurp", f"repos/{repo}/{path}?state=open&per_page=100"],
        text=True,
        capture_output=True,
        check=False,
    )
    return (
        [alert for page in json.loads(done.stdout) for alert in page]
        if done.returncode == 0
        else None
    )


def line(name, found, severity):
    if found is None:
        return f"- {name}: this workflow may not read them"
    counts = Counter(severity(alert) for alert in found)
    return f"- {name}: " + (
        ", ".join(f"{counts[s]} {s}" for s in SEVERITIES if counts[s]) or "none open"
    )


def summary(repo):
    return [
        *(line(name, alerts(repo, path), severity) for name, (path, severity) in SOURCES.items()),
        f"- details, for members: https://github.com/{repo}/security",
    ]
