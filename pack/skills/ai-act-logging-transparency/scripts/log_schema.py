#!/usr/bin/env python3
"""Print the canonical event header and per-system transparency rows.

Exit 0 on a completed print; 2 on malformed input."""
import sys
from pathlib import Path

HEADER = ("event_id,timestamp_utc,system_id,component,model_version,"
          "input_ref,output_ref,confidence,oversight_action,"
          "oversight_actor")


def main() -> int:
    if len(sys.argv) < 2:
        print("usage: log_schema.py <systems.yaml>", file=sys.stderr)
        return 2
    try:
        import yaml
        data = yaml.safe_load(Path(sys.argv[1]).read_text(encoding="utf-8"))
    except Exception as exc:
        print(f"cannot read systems file: {exc}", file=sys.stderr)
        return 2
    systems = data.get("systems", []) if isinstance(data, dict) else []
    print(f"LOGSCHEMA: {HEADER}")
    print("RETENTION: provider and deployer each keep logs at least "
          "six months (Art 12, 19(1), 26(6))")
    for row in systems:
        name = row.get("system", "?")
        outputs = ",".join(row.get("synthetic_outputs", [])) or "none"
        synthetic = outputs != "none"
        print(f"TRANSPARENCY: {name} | interaction="
              f"{row.get('interaction', '?')} | synthetic={outputs} | "
              f"deepfake={row.get('deepfake_resemblance', '?')} | "
              f"emotion_biometric={row.get('emotion_biometric', '?')}")
        if synthetic or row.get("deepfake_resemblance") is True:
            print(f"  MARKING: {row.get('mechanism', 'UNSET')}")
    print("DUTY: Article 50 in force since 2026-08-02; marking for "
          "pre-existing systems by 2026-12-02")
    return 0


if __name__ == "__main__":
    sys.exit(main())
