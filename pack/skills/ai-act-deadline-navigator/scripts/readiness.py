#!/usr/bin/env python3
"""Readiness scorer: prints one line per milestone with headroom or
lateness, a 0-100 READINESS score, and the next due dates. Live
exposure (Article 5 / Article 50) weights double. Exit 0 on a
completed print; 2 on malformed input."""
import sys
from datetime import date
from pathlib import Path

WEIGHT = {"live-exposure": 2.0}
STATUS_SCORE = {"done": 1.0, "in-progress": 0.5, "open": 0.0,
                "blocked": 0.0}


def main() -> int:
    if len(sys.argv) < 2:
        print("usage: readiness.py <milestones.yaml>", file=sys.stderr)
        return 2
    try:
        import yaml
        data = yaml.safe_load(Path(sys.argv[1]).read_text(encoding="utf-8"))
    except Exception as exc:
        print(f"cannot read milestones: {exc}", file=sys.stderr)
        return 2
    rows = data.get("milestones", []) if isinstance(data, dict) else []
    today = date.today()
    total = 0.0
    achieved = 0.0
    open_items = []
    for row in rows:
        name = row.get("milestone", "?")
        family = row.get("family", "other")
        status = row.get("status", "open")
        due = date.fromisoformat(str(row.get("due", "2027-12-02")))
        weight = WEIGHT.get(family, 1.0)
        total += weight
        achieved += weight * STATUS_SCORE.get(status, 0.0)
        if status != "done":
            days = (due - today).days
            tail = f"{days} days headroom" if days >= 0 \
                else f"{-days} days LATE"
            open_items.append((due, name, family, status, tail))
            print(f"MILESTONE: {name} [{family}] due "
                  f"{due.isoformat()} {status} - {tail}")
    score = round(100 * achieved / total) if total else 100
    print(f"READINESS: {score}/100 as of {today.isoformat()} "
          f"(live-exposure weighted double)")
    open_items.sort()
    for due, name, _, _, _ in open_items[:3]:
        print(f"NEXT: {name} ({due.isoformat()})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
