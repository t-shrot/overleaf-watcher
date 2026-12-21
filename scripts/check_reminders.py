"""Send the reminders set on projects in data/projects.json.

A reminder has a date, a text, and optionally repeat_months. When its date
arrives it opens a GitHub issue (GitHub emails you about it). A repeating
reminder comes back every N months until it is marked done or the project is
archived. Each occurrence is sent only once.
"""
import calendar
import datetime as dt
import os
import sys

from common import load_data, load_state, open_issue, project_marker, save_state

STATE_FILE = "reminders.json"


def as_date(v):
    return dt.date.fromisoformat(str(v).strip()[:10])


def add_months(d, months):
    m = d.month - 1 + int(months)
    year, month = d.year + m // 12, m % 12 + 1
    return dt.date(year, month, min(d.day, calendar.monthrange(year, month)[1]))


def latest_occurrence(r, today):
    """The most recent date on or before today when this reminder is due."""
    due = as_date(r["date"])
    if due > today:
        return None
    repeat = int(r.get("repeat_months") or 0)
    if repeat <= 0:
        return due
    n = 0
    while add_months(due, (n + 1) * repeat) <= today:
        n += 1
    return add_months(due, n * repeat)


def overleaf_link(p):
    o = str(p.get("overleaf") or "").strip()
    if not o:
        return None
    return o if o.startswith("http") else f"https://www.overleaf.com/project/{o}"


def main():
    data = load_data()
    today = as_date(os.environ.get("TODAY_OVERRIDE") or dt.date.today().isoformat())
    state = load_state(STATE_FILE)
    sent = set(state.get("sent", []))

    types = {t.get("id"): t for t in data["settings"].get("types") or []}
    for p in data["projects"]:
        if p.get("active", True) is False:
            continue
        name = p.get("name") or "Untitled project"
        for r in p.get("reminders") or []:
            if r.get("done") or not r.get("date"):
                continue
            try:
                occ = latest_occurrence(r, today)
            except ValueError:
                print(f"[{name}] bad reminder date: {r.get('date')}", file=sys.stderr)
                continue
            if not occ:
                continue
            key = f"{p.get('id')}|{r.get('id')}|{occ.isoformat()}"
            if key in sent:
                continue
            text = r.get("text") or "Reminder"
            t = types.get(p.get("type")) or {}
            lines = [f"**Project:** {name}" + (f" ({t['name']})" if t.get("name") else "")]
            if p.get("stage"):
                lines.append(f"**Stage:** {p['stage']}")
            if p.get("venue"):
                lines.append(f"**{t.get('venueLabel') or 'Venue'}:** {p['venue']}")
            if p.get("people"):
                lines.append(f"**{t.get('peopleLabel') or 'People'}:** {p['people']}")
            link = overleaf_link(p)
            if link:
                lines.append(f"**Overleaf:** {link}")
            lines += ["", f"### {text}", f"Set for {occ.isoformat()}."]
            if int(r.get("repeat_months") or 0) > 0:
                lines.append(f"Repeats every {r['repeat_months']} month(s) until marked done.")
            log = p.get("log") or []
            if log:
                lines += ["", "### Recent history"]
                for e in sorted(log, key=lambda e: e.get("date", ""))[-5:]:
                    lines.append(f"- {e.get('date', '')}: {e.get('text', '')}")
            if p.get("notes"):
                lines += ["", "### Notes", str(p["notes"])]
            lines += ["", project_marker(p)]
            if open_issue(f"Reminder: {name} - {text}", "\n".join(lines),
                          labels=["reminder"]):
                sent.add(key)

    state["sent"] = sorted(sent)
    save_state(STATE_FILE, state)
    return 0


if __name__ == "__main__":
    sys.exit(main())
