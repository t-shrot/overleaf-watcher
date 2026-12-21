"""Check Overleaf projects for changes and open a GitHub issue for each change.

Reads data/projects.json, pulls each project through Overleaf's Git
integration, compares it with the version seen last time (state/projects.json)
and reports what changed and who changed it.
"""
import datetime as dt
import os
import re
import subprocess
import sys
import tempfile

from common import load_data, load_state, open_issue, project_marker, save_state

STATE_FILE = "projects.json"
MAX_DIFF_CHARS = 15000
FAILURES_BEFORE_ALERT = 4  # consecutive failed checks before an alert issue


def project_id(raw):
    """Accept a bare id or a full Overleaf URL."""
    m = re.search(r"[0-9a-f]{24}", str(raw))
    return m.group(0) if m else str(raw).strip()


def git(*args, cwd=None):
    return subprocess.run(
        ["git", *args], cwd=cwd, capture_output=True, text=True, check=True
    ).stdout


def clone(pid, dest, token):
    base = os.environ.get("OVERLEAF_GIT_BASE", "https://git.overleaf.com")
    if base.startswith("https://"):
        url = base.replace("https://", f"https://git:{token}@", 1) + f"/{pid}"
    else:  # local path, used for testing
        url = f"{base}/{pid}"
    try:
        subprocess.run(
            ["git", "clone", "--quiet", url, dest],
            capture_output=True, text=True, check=True,
        )
    except subprocess.CalledProcessError as e:
        msg = (e.stderr or "").replace(token, "***") if token else e.stderr
        raise RuntimeError(msg.strip() or "git clone failed") from None


def matches_ignored(name, email, ignored):
    who = f"{name} {email}".lower()
    return any(i.lower() in who for i in ignored)


def describe_change(repo, prev, head, pid, name):
    commits = git(
        "log", f"{prev}..{head}", "--format=%an%x1f%ae%x1f%aI%x1f%s", cwd=repo
    ).strip().splitlines()
    rows = [c.split("\x1f") for c in commits if c]
    authors = sorted({r[0] or r[1] or "unknown" for r in rows})
    stat = git("diff", "--stat", prev, head, cwd=repo).rstrip()
    raw = git("diff", "--word-diff=plain", "-U1", prev, head, cwd=repo)
    out = []
    for line in raw.splitlines():
        if line.startswith("diff --git "):
            out.append(f"\n=== {line.split(' b/', 1)[-1]} ===")
        elif line.startswith(("index ", "--- ", "+++ ", "new file mode",
                              "deleted file mode", "similarity index")):
            continue
        else:
            out.append(line)
    diff = "\n".join(out)
    truncated = len(diff) > MAX_DIFF_CHARS
    diff = diff[:MAX_DIFF_CHARS].replace("```", "`​``")

    lines = [
        f"**Project:** [{name}](https://www.overleaf.com/project/{pid})",
        f"**Changed by:** {', '.join(authors) if authors else 'unknown'}",
        "",
        "### Files changed",
        "```",
        stat or "(no file-level changes)",
        "```",
        "",
        "### What changed",
        "Removed text appears as `[-like this-]` and added text as `{+like this+}`.",
        "",
        "```text",
        diff.strip() or "(no text differences)",
        "```",
    ]
    if truncated:
        lines.append("\n_The change is long, so only the beginning is shown. "
                     "Open the project's History in Overleaf to see all of it._")
    return "\n".join(lines), rows


def main():
    data = load_data()
    projects = [p for p in data["projects"]
                if p.get("overleaf") and p.get("watch_changes", True)]
    ignored = [str(i) for i in (data["settings"].get("ignore_authors") or []) if str(i).strip()]
    token = os.environ.get("OVERLEAF_TOKEN", "")
    if not projects:
        print("No projects with an Overleaf link to watch.")
        return 0
    state = load_state(STATE_FILE)
    if not token and not os.environ.get("OVERLEAF_GIT_BASE"):
        print("OVERLEAF_TOKEN secret is missing.", file=sys.stderr)
        if not state.get("_missing_token_reported"):
            if open_issue(
                "Overleaf watcher: the OVERLEAF_TOKEN secret is missing",
                "Add your Overleaf Git token as a repository secret named "
                "`OVERLEAF_TOKEN` (Settings → Secrets and variables → Actions). "
                "See the README for the steps.",
                labels=["setup"],
            ):
                state["_missing_token_reported"] = True
                save_state(STATE_FILE, state)
        return 0
    state.pop("_missing_token_reported", None)

    now = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
    newly_watched = []

    for p in projects:
        name = p.get("name") or "Untitled project"
        pid = project_id(p["overleaf"])
        marker = project_marker(p)
        entry = state.setdefault(pid, {})
        entry["name"] = name
        with tempfile.TemporaryDirectory() as tmp:
            repo = os.path.join(tmp, "p")
            try:
                clone(pid, repo, token)
            except RuntimeError as e:
                entry["failures"] = entry.get("failures", 0) + 1
                print(f"[{name}] could not be read: {e}", file=sys.stderr)
                if entry["failures"] == FAILURES_BEFORE_ALERT:
                    open_issue(
                        f"Overleaf watcher can't read '{name}'",
                        f"The last {FAILURES_BEFORE_ALERT} checks of "
                        f"[{name}](https://www.overleaf.com/project/{pid}) failed.\n\n"
                        "Common causes: the Git token expired or was deleted, the "
                        "project id is wrong, you lost access to the project, or "
                        "the project's owner has no Overleaf premium plan "
                        "(Git access needs one).\n\nLast error:\n```\n"
                        f"{str(e)[:1500]}\n```\n{marker}",
                        labels=["problem"],
                    )
                continue

            try:
                head = git("rev-parse", "HEAD", cwd=repo).strip()
            except subprocess.CalledProcessError:
                print(f"[{name}] project is empty - skipping", file=sys.stderr)
                continue
            entry["failures"] = 0
            prev = entry.get("head")
            entry["last_checked"] = now

            if not prev:
                entry["head"] = head
                newly_watched.append((name, pid))
                print(f"[{name}] now watching (at {head[:8]})")
                continue
            if prev == head:
                print(f"[{name}] no change")
                continue

            known = subprocess.run(
                ["git", "cat-file", "-e", f"{prev}^{{commit}}"], cwd=repo
            ).returncode == 0
            if not known:
                body = (f"**Project:** [{name}](https://www.overleaf.com/project/{pid})\n\n"
                        "The project changed, but its earlier version is no longer in "
                        "Overleaf's Git history, so the exact changes can't be shown. "
                        "Open the project's History in Overleaf to see them.\n" + marker)
                open_issue(f"Overleaf: '{name}' changed", body, labels=["overleaf-change"])
                entry["head"] = head
                entry["last_change"] = now
                continue

            body, rows = describe_change(repo, prev, head, pid, name)
            body += "\n" + marker
            only_me = ignored and rows and all(
                matches_ignored(r[0], r[1], ignored) for r in rows
            )
            if only_me:
                print(f"[{name}] changed, but only by you - no alert")
            else:
                who = sorted({r[0] for r in rows if r[0]})
                suffix = f" by {', '.join(who)}" if who else ""
                if not open_issue(f"Overleaf: '{name}' changed{suffix}", body,
                                  labels=["overleaf-change"]):
                    continue  # keep old head so the next run reports it again
            entry["head"] = head
            entry["last_change"] = now

    # forget projects no longer watched
    keep = {project_id(p["overleaf"]) for p in projects}
    for pid in list(state):
        if pid not in keep:
            del state[pid]

    if newly_watched:
        listing = "\n".join(
            f"- [{n}](https://www.overleaf.com/project/{i})" for n, i in newly_watched
        )
        open_issue(
            "Overleaf watcher: now watching " + (
                f"{len(newly_watched)} projects" if len(newly_watched) > 1
                else f"'{newly_watched[0][0]}'"),
            "Setup worked. From now on you'll get an issue (and an email) "
            f"whenever one of these changes:\n\n{listing}\n\n"
            "You can close this issue.",
            labels=["setup"],
        )

    save_state(STATE_FILE, state)
    return 0


if __name__ == "__main__":
    sys.exit(main())
