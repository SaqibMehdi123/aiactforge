#!/usr/bin/env python3
"""Tier classification helper: prints the decision trail for a profile.

Reads a system profile JSON and prints the tier with the Annex point,
the 6(3) filter status and the evidence trail. Human confirmation of
the memo is mandatory; this script makes the trail reproducible.
Exit 0 on a completed classification, 2 on malformed input.
"""
import json
import sys
from pathlib import Path

ANNEX3_POINTS = {
    1: "biometrics",
    2: "critical infrastructure",
    3: "education and vocational training",
    4: "employment and workers management",
    5: "essential services, credit scoring, insurance pricing",
    6: "law enforcement",
    7: "migration, asylum and border control",
    8: "administration of justice and democratic processes",
}


def main() -> int:
    if len(sys.argv) < 2:
        print("usage: checklist.py <system-profile.json>", file=sys.stderr)
        return 2
    path = Path(sys.argv[1])
    try:
        profile = json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:
        print(f"cannot read profile: {exc}", file=sys.stderr)
        return 2

    system = profile.get("system", "<unnamed>")
    if profile.get("embedded_in_regulated_product"):
        print(f"TIER: high-risk-annex1 (Article 6(1)) for {system}")
        print("ROUTE: safety component of an Annex I regulated product")
        return 0
    point = profile.get("annex3_point", "")
    if point:
        number = int("".join(ch for ch in point if ch.isdigit())[:1] or 0)
        area = ANNEX3_POINTS.get(number, "unmapped point")
        if profile.get("article63_filter"):
            print(f"TIER: minimal-6(3)-documented for {system}")
            print(f"ROUTE: Annex III {area} matched, Article 6(3) "
                  "filter applied - documentation and registration "
                  "still required (Article 6(4))")
        else:
            print(f"TIER: high-risk-annex3 (Article 6(2)) for {system}")
            print(f"ROUTE: Annex III {area}")
    elif profile.get("synthetic_content") or profile.get("interacts_with_persons"):
        print(f"TIER: transparency (Article 50) for {system}")
    else:
        print(f"TIER: minimal for {system}")
        print("ROUTE: no Annex I product, no Annex III point, no "
              "Article 50 duty identified in the profile")

    for item in profile.get("evidence_plus", []):
        print(f"EVIDENCE+: {item}")
    for item in profile.get("evidence_minus", []):
        print(f"EVIDENCE-: {item}")
    print(f"ROLE: {profile.get('role', 'unknown')}")
    print("DECISION: confirm this tier in the classification memo with "
          "the decider named and dated")
    return 0


if __name__ == "__main__":
    sys.exit(main())
