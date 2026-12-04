# -*- coding: utf-8 -*-
"""Cursor target exporter (SRS FR-EXPORT-4; SDS table 3, module M4).

Emits both surfaces Cursor consumes:

* a classic rule at ``.cursor/rules/<name>.mdc`` with description-driven
  frontmatter and ``alwaysApply: false``;
* native skill folder copies under ``.cursor/skills/<name>/`` and the
  agent-agnostic ``.agents/skills/<name>/``.
"""
from __future__ import annotations

from pathlib import Path
from typing import Tuple

from ..ziputil import iter_files
from .base import ExportContext, ExportResult, license_for, materialise_skill

INSTALL_MD = """# Installing AI Act Kit skills on Cursor

Copy the two hidden trees from this directory into your project root
(the names already match what Cursor expects):

```bash
cp -R .cursor/rules/*  <your-project>/.cursor/rules/
cp -R .cursor/skills/* <your-project>/.cursor/skills/
cp -R .agents/skills/* <your-project>/.agents/skills/
```

## What lands where

* ``.cursor/rules/<name>.mdc`` — a classic Cursor rule whose
  description drives when Cursor loads it (alwaysApply is false, so it
  activates on matching context instead of every turn). The rule points
  the agent at the full skill.
* ``.cursor/skills/<name>/`` — the native Cursor skills location with
  the complete skill folder (SKILL.md plus references and scripts).
* ``.agents/skills/<name>/`` — the agent-agnostic location that the
  open agent-skills tooling (``npx skills``) and other agents read.

Alternatively install straight from the skills.sh layout of this pack:

```bash
npx skills add <owner>/<repo> --skill <name> -a cursor
```

Scripts keep their executable bit; re-enable with
`chmod +x .cursor/skills/<name>/scripts/*` after a zip extraction.
"""


def _rule_mdc(skill) -> str:
    description = str(skill.frontmatter.get("description", "")).strip()
    if "\n" in description:
        description = description.replace("\n", " ")
    body = [
        "---",
        "description: " + _yaml_safe_scalar(description),
        "globs: ",
        "alwaysApply: false",
        "---",
        "",
        "# " + skill.name,
        "",
        "When this rule activates, read and follow the full skill at "
        "`.cursor/skills/" + skill.name + "/SKILL.md` (supporting files "
        "are in the same folder) before performing the task. The skill "
        "is the authoritative procedure; this rule only routes to it.",
        "",
    ]
    return "\n".join(body)


def _yaml_safe_scalar(text: str) -> str:
    """Quote a plain scalar for single-line YAML frontmatter."""
    if not text:
        return '""'
    if any(ch in text for ch in ":#{}[]&*!|>'\"%@`") or text.strip() != text:
        return '"' + text.replace("\\", "\\\\").replace('"', '\\"') + '"'
    return text


def export(pack, out_dir: Path, *, ctx: ExportContext) -> ExportResult:
    """Compile the pack for the cursor target."""
    violations: list = []
    for skill in pack.skills:
        for base in (".cursor/skills", ".agents/skills"):
            dest = out_dir / base / skill.name
            problems = materialise_skill(pack, skill, dest,
                                        license_value=license_for(
                                            skill, ctx, "cursor"))
            violations.extend(problems)
        rule = out_dir / ".cursor" / "rules" / f"{skill.name}.mdc"
        rule.parent.mkdir(parents=True, exist_ok=True)
        rule.write_text(_rule_mdc(skill), encoding="utf-8")

    (out_dir / "INSTALL.md").write_text(INSTALL_MD, encoding="utf-8")

    from .base import post_validate
    violations.extend(post_validate(out_dir))
    files = tuple(iter_files(out_dir))
    skipped: Tuple[str, ...] = ()
    return ExportResult("cursor", out_dir, files,
                        tuple(violations), skipped)
