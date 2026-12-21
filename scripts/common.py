"""Shared helpers: project data, state files, GitHub issue creation.

Uses only the Python standard library.
"""
import json
import os
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_FILE = ROOT / "data" / "projects.json"
STATE_DIR = ROOT / "state"


def load_data():
    if not DATA_FILE.exists():
        return {"settings": {}, "projects": []}
    with open(DATA_FILE, encoding="utf-8") as f:
        data = json.load(f)
    data.setdefault("settings", {})
    data.setdefault("projects", [])
    return data


def load_state(name):
    path = STATE_DIR / name
    if not path.exists():
        return {}
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def save_state(name, data):
    STATE_DIR.mkdir(exist_ok=True)
    with open(STATE_DIR / name, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False, sort_keys=True)
        f.write("\n")


def project_marker(project):
    """Hidden marker in issue bodies, so the window can match issues to projects."""
    return f"<!-- project:{project.get('id', '')} -->"


def open_issue(title, body, labels=None):
    """Open a GitHub issue assigned to the repo owner, so GitHub emails them.

    With DRY_RUN=1 (or no GITHUB_TOKEN) the issue is printed instead.
    """
    repo = os.environ.get("GITHUB_REPOSITORY")
    token = os.environ.get("GITHUB_TOKEN")
    owner = os.environ.get("GITHUB_REPOSITORY_OWNER")
    if os.environ.get("DRY_RUN") == "1" or not (repo and token):
        print("=" * 70)
        print("ISSUE:", title)
        print("LABELS:", labels)
        print("-" * 70)
        print(body)
        print("=" * 70)
        return True

    payload = {"title": title[:250], "body": body[:60000]}
    if owner:
        payload["assignees"] = [owner]
    if labels:
        payload["labels"] = labels
    req = urllib.request.Request(
        f"https://api.github.com/repos/{repo}/issues",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req) as resp:
            data = json.load(resp)
            print(f"Opened issue #{data.get('number')}: {title}")
            return True
    except Exception as e:  # keep going; the next run will retry
        print(f"Could not open issue '{title}': {e}", file=sys.stderr)
        return False
