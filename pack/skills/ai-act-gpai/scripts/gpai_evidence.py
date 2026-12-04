#!/usr/bin/env python3
"""Per-model GPAI evidence checklist and request letter draft.

Exit 0 on a completed print; 2 on malformed input."""
import sys
from pathlib import Path

BASE = [
    ("53(1)(a)", "technical documentation (Annex XI) and Annex XII "
                 "information package"),
    ("53(1)(b)", "published copyright policy with opt-out respect"),
    ("53(1)(c)", "publicly available training-content summary"),
    ("54", "authorised representative in the Union"),
]
SYSTEMIC = [
    ("55(1)(a)", "model evaluation and adversarial testing evidence"),
    ("55(1)(b)", "systemic-risk mitigation and serious-incident "
                 "reporting to the AI Office"),
    ("55(1)(c)", "cybersecurity protection of model weights"),
]


def main() -> int:
    if len(sys.argv) < 2:
        print("usage: gpai_evidence.py <models.yaml>", file=sys.stderr)
        return 2
    try:
        import yaml
        data = yaml.safe_load(Path(sys.argv[1]).read_text(encoding="utf-8"))
    except Exception as exc:
        print(f"cannot read models file: {exc}", file=sys.stderr)
        return 2
    models = data.get("models", []) if isinstance(data, dict) else []
    for row in models:
        name = row.get("model", "?")
        print(f"GPAI: {name} ({row.get('provider', '?')}) - "
              f"{row.get('use', '?')}")
        items = BASE + (SYSTEMIC if row.get("systemic_risk") else [])
        for article, item in items:
            print(f"  EVIDENCE: [Art {article}] {item}")
        print("  REQUEST: answer per item with the document or a "
              "dated commitment")
    print("GPAI-NOTE: duties apply since 2025-08-02; Code of Practice "
          "published 2025-07-10 compliance presumption")
    return 0


if __name__ == "__main__":
    sys.exit(main())
