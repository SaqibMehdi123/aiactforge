#!/usr/bin/env python3
"""Print the six Article 27(1) FRIA elements with drafting prompts.

Exit 0 on a completed print; 2 on argument error."""
import sys

ELEMENTS = [
    ("(a)", "processes and context: the deployer's workflow the "
            "system is used in, its intended purpose and conditions, "
            "per the provider's instructions for use"),
    ("(b)", "period and frequency of each intended use"),
    ("(c)", "categories of natural persons and groups likely to be "
            "affected in the specific context, including at-risk "
            "groups present"),
    ("(d)", "specific risks of harm to those categories, through the "
            "Charter lens, using the provider's Article 13 "
            "information"),
    ("(e)", "human oversight measures actually implemented, per the "
            "instructions for use"),
    ("(f)", "measures if the risks materialise: governance, complaint "
            "mechanisms, escalation, suspension triggers"),
]


def main() -> int:
    system = sys.argv[1] if len(sys.argv) > 1 else "<system>"
    print(f"FRIA: {system} - Article 27(1) elements")
    for tag, prompt in ELEMENTS:
        print(f"  {tag}: {prompt}")
    print("FRIA-NOTE: notify the market surveillance authority of the "
          "results; reuse only where the context genuinely matches")
    return 0


if __name__ == "__main__":
    sys.exit(main())
