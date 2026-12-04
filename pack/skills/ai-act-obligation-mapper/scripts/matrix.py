#!/usr/bin/env python3
"""Obligation matrix helper: prints one line per obligation with role,
owner, due and status, then per-role counts. Exit 0 on a completed
print, 2 on malformed input."""
import sys
from pathlib import Path


def main() -> int:
    if len(sys.argv) < 2:
        print("usage: matrix.py <roles.yaml>", file=sys.stderr)
        return 2
    try:
        import yaml
        data = yaml.safe_load(Path(sys.argv[1]).read_text(encoding="utf-8"))
    except Exception as exc:
        print(f"cannot read roles file: {exc}", file=sys.stderr)
        return 2
    roles = data.get("roles") if isinstance(data, dict) else None
    if not isinstance(roles, dict) or not roles:
        print("roles file must map role names to obligation lists",
              file=sys.stderr)
        return 2

    rows = 0
    unassigned = 0
    for role, block in sorted(roles.items()):
        obligations = block.get("obligations", []) if isinstance(block, dict) else []
        for item in obligations:
            rows += 1
            owner = item.get("owner", "")
            if not owner:
                unassigned += 1
            systems = ",".join(item.get("systems", [])) or "-"
            print(f"OBLIGATION: Art {item.get('article', '?')} "
                  f"[{role}] {item.get('obligation', '?')} | owner="
                  f"{owner or 'UNASSIGNED'} | systems={systems} | "
                  f"due={item.get('due', '?')} | {item.get('status', '?')}")
        print(f"ROLE: {role} has {len(obligations)} obligations")
    print(f"ROWS: {rows}")
    print(f"UNASSIGNED: {unassigned}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
