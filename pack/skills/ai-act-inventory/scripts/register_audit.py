#!/usr/bin/env python3
"""Audit an AI systems register (YAML) and print the gap list.

Reads the register file, checks required fields per the schema, and
prints one GAP line per finding plus a summary. Exit code 0 always
(gaps are findings, not script failures); malformed input exits 2.
"""
import sys
from pathlib import Path

REQUIRED = ("system", "owner", "purpose", "roles", "tier",
            "data_categories", "in_service_since", "status")


def main() -> int:
    if len(sys.argv) < 2:
        print("usage: register_audit.py <register.yaml>", file=sys.stderr)
        return 2
    path = Path(sys.argv[1])
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as exc:
        print(f"cannot read {path}: {exc}", file=sys.stderr)
        return 2
    try:
        import yaml
        rows = yaml.safe_load(text)
    except Exception as exc:
        print(f"malformed register: {exc}", file=sys.stderr)
        return 2

    if not isinstance(rows, list):
        print("register must be a YAML list of rows", file=sys.stderr)
        return 2

    gaps = 0
    unclassified = 0
    print("GAPS:")
    for index, row in enumerate(rows, start=1):
        if not isinstance(row, dict):
            print(f"GAP row {index}: not a mapping")
            gaps += 1
            continue
        for field in REQUIRED:
            value = row.get(field)
            if value is None or value == "" or value == []:
                print(f"GAP row {index} ({row.get('system', '?')}): "
                      f"missing field '{field}'")
                gaps += 1
        roles = row.get("roles")
        if roles is not None and not isinstance(roles, list):
            print(f"GAP row {index}: roles must be a list")
            gaps += 1
        if row.get("tier") == "unclassified":
            unclassified += 1
    print(f"ROWS: {len(rows)}")
    print(f"GAPS: {gaps}")
    print(f"UNCLASSIFIED: {unclassified}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
