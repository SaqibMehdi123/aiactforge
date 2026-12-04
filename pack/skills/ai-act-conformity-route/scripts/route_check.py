#!/usr/bin/env python3
"""Article 43 route helper: prints the route, its basis and the step
plan for a system profile. Exit 0 on a completed print; 2 on bad
input."""
import json
import sys
from pathlib import Path

STEPS = [
    "STEP: complete Annex IV technical documentation",
    "STEP: quality management system (Article 17) for providers",
    "STEP: run the conformity assessment evidence collection",
    "STEP: draw up the Article 47 declaration of conformity",
    "STEP: affix CE marking (Article 48)",
    "STEP: register in the EU database (Article 49)",
]


def main() -> int:
    if len(sys.argv) < 2:
        print("usage: route_check.py <system-profile.json>",
              file=sys.stderr)
        return 2
    try:
        profile = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    except Exception as exc:
        print(f"cannot read profile: {exc}", file=sys.stderr)
        return 2
    system = profile.get("system", "<unnamed>")
    point = profile.get("annex3_point", "")
    if profile.get("embedded_in_regulated_product"):
        route = ("ROUTE: sectoral product legislation (Article 43(2); "
                 "internal control where the sectoral route has no "
                 "provisions)")
    elif point.startswith("point 1"):
        route = ("ROUTE: notified body (Article 43(1) - Annex III "
                 "point 1 biometric systems cannot be self-certified)")
    elif point:
        route = ("ROUTE: internal control (Article 43(2) - Annex III "
                 "points 2 to 8, including credit scoring and life and "
                 "health insurance pricing)")
    else:
        route = "ROUTE: not high-risk - no Article 43 assessment owed"
    print(f"ROUTE-CHECK: {system}")
    print(route)
    if point:
        print(f"ANNEX-III: {point}")
    for step in STEPS:
        print(step)
    print("NOTE: substantial modification outside the pre-determined "
          "set triggers a new assessment (and usually provider status)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
