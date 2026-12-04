#!/usr/bin/env python3
"""Article 5 prohibited-practice screen (rule-based first pass).

Reads a practices YAML file and prints one verdict line per practice:
BAN (a prohibition pattern matches), CHECK (signals present but facts
missing), or PASS. Human review remains mandatory; the script exists
to make the verdict trail reproducible. Exit 0 on a completed screen,
2 on malformed input.
"""
import sys
from pathlib import Path

# one rule per Article 5(1) item plus the two December-2026 additions
RULES = [
    ("5(1)(a)", ("subliminal", "manipulat"),
     "subliminal or manipulative techniques distorting behaviour", (), ()),
    ("5(1)(b)", ("exploit",),
     "exploiting age/disability/situation vulnerabilities",
     ("vulnerab", "minor", "disabilit", "elderly"), ()),
    ("5(1)(c)", ("social",),
     "social scoring with detrimental treatment",
     ("scor", "rank", "classif"), ()),
    ("5(1)(d)", ("face",),
     "untargeted scraping of facial images",
     ("scrap", "cctv", "internet", "untargeted"), ()),
    ("5(1)(e)", ("emotion",),
     "emotion recognition at work or in education",
     ("workplace", "employee", "staff", "school", "education",
      "call centre", "pupil", "worker"), ()),
    ("5(1)(f)", ("biometric categor",),
     "biometric categorisation inferring sensitive attributes",
     ("race", "religio", "sexual orient", "ethnic", "polit"), ()),
    ("5(1)(g)", ("remote biometric identif",),
     "live remote biometric identification for law enforcement",
     ("real-time", "live", "real time"),
     ("law enforcement", "polic")),
    ("5(1)(h)", ("profil",),
     "crime prediction from profiling alone",
     ("criminal", "offend", "predict"), ()),
    ("5(new)", ("nudif",),
     "generating non-consensual intimate imagery",
     ("non-consensual", "nude", "intimate"), ()),
    ("5(new)", ("child sexual abuse",),
     "generating child sexual abuse material", (), ()),
]


def main() -> int:
    if len(sys.argv) < 2:
        print("usage: ban_check.py <practices.yaml>", file=sys.stderr)
        return 2
    path = Path(sys.argv[1])
    try:
        import yaml
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except Exception as exc:
        print(f"cannot read practices: {exc}", file=sys.stderr)
        return 2
    if not isinstance(data, list):
        print("practices file must be a YAML list", file=sys.stderr)
        return 2

    verdicts = []
    for index, entry in enumerate(data, start=1):
        if not isinstance(entry, dict):
            continue
        system = str(entry.get("system", f"entry-{index}"))
        description = " ".join(str(v) for v in entry.values()).lower()
        matched = None
        for article, required, label, contexts, extra in RULES:
            if not all(word in description for word in required):
                continue
            if contexts and not any(word in description
                                    for word in contexts):
                continue
            if extra and not any(word in description for word in extra):
                continue
            matched = (article, label)
            break
        if matched:
            verdicts.append((system, "BAN", matched[0], matched[1]))
        elif any(word in description for word in
                ("emotion", "biometric", "scor", "profil", "scrap",
                 "manipulat", "deceptiv", "nude", "scoring")):
            verdicts.append((system, "CHECK", "-", "signals present; "
                             "facts incomplete"))
        else:
            verdicts.append((system, "PASS", "-", "no Article 5 pattern "
                             "matched in the description"))

    for system, verdict, article, why in verdicts:
        print(f"{verdict}: {system} [{article}] {why}")
    bans = sum(1 for v in verdicts if v[1] == "BAN")
    checks = sum(1 for v in verdicts if v[1] == "CHECK")
    passes = sum(1 for v in verdicts if v[1] == "PASS")
    print(f"SCREEN: {len(verdicts)} practices, "
          f"{bans} ban, {checks} check, {passes} pass")
    return 0


if __name__ == "__main__":
    sys.exit(main())
