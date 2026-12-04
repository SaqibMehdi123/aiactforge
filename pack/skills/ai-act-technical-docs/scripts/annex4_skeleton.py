#!/usr/bin/env python3
"""Print the Annex IV skeleton with evidence checklists for a system.

Exit 0 on a completed print; 2 on argument error."""
import sys

SECTIONS = [
    ("1", "General description of the AI system",
     ["intended purpose and persons affected",
      "interaction with hardware and software",
      "versions of software or firmware",
      "forms in which the system is placed on the market",
      "instructions for use attached"]),
    ("2", "Elements of the AI system and its development process",
     ["development methods and steps",
      "design specifications and system architecture",
      "data requirements",
      "assessment of human oversight measures",
      "pre-determined changes",
      "validation and testing procedures",
      "cybersecurity measures"]),
    ("3", "Monitoring, functioning and control",
     ["capabilities and performance limitations",
      "foreseeable unintended outcomes and risk sources",
      "human oversight measures",
      "specifications on input data"]),
    ("4", "Risk management system (Article 9)",
     ["lifecycle risk identification",
      "mitigation measures and residual risks",
      "review cadence and owners"]),
    ("5", "Data and data governance (Article 10)",
     ["training, validation and testing datasets",
      "provenance and collection process",
      "labelling methodology and error rates",
      "dataset statistics and bias analysis"]),
    ("6", "Pre-determined changes and change log",
     ["change log entries over the system lifetime"]),
    ("7", "Post-market monitoring plan (Article 72)",
     ["monitoring methodology and indicators",
      "reporting lines and cadence"]),
    ("8", "Serious incident reporting (Article 73)",
     ["in-service detection flow",
      "reporting contacts and forms"]),
]


def main() -> int:
    system = sys.argv[1] if len(sys.argv) > 1 else "<system>"
    print(f"SKELETON: Annex IV technical documentation for {system}")
    for number, title, items in SECTIONS:
        print(f"SECTION {number}: {title}")
        for item in items:
            print(f"  - [ ] {item}")
    print("NOTE: cross-check the consolidated Annex IV on EUR-Lex "
          "before the conformity assessment")
    return 0


if __name__ == "__main__":
    sys.exit(main())
