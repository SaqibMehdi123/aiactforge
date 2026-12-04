# -*- coding: utf-8 -*-
"""skills.sh target exporter (SRS FR-EXPORT-2; SDS table 3, module M4).

Emits a repository-shaped tree: ``skills/<name>/`` within the CLI's
three-level discovery depth, a ``skills.sh.json`` paths file at the
repository root, and a README documenting the ``npx skills add`` flow.
Every emitted SKILL.md passes strict validation (verified together with
FR-EXPORT-6 by the base post-validation pass).
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Tuple

from ..ziputil import iter_files
from .base import (ExportContext, ExportResult, license_for,
                   materialise_skill, post_validate)

README_MD = """# AI Act Kit skills (open agent skills layout)

This repository is shaped for the open agent-skills ecosystem
(skills.sh): each directory under `skills/` is one self-contained skill
(a `SKILL.md` plus supporting files), inside the CLI's three-level
discovery depth.

## Install into your agent

```bash
npx skills add <owner>/<this-repo>            # choose skills + agents
npx skills add <owner>/<this-repo> --skill <name> -a claude-code
```

Supported agents include Claude Code, Cursor, Codex, OpenCode and
dozens more; the CLI installs each chosen skill into the right
directory for the chosen agent (e.g. `.claude/skills/` for Claude Code,
`.agents/skills/` for Cursor) and records them in `skills-lock.json`.

## Manual install
Copy `skills/<name>/` into your agent's skill directory (for Claude
Code: `.claude/skills/` in the project, or `~/.claude/skills/` for all
projects).

## Manifest
`skills.sh.json` lists the skill paths explicitly:

```json
{ "$schema": "https://skills.sh/schemas/skills.sh.schema.json",
  "paths": ["./skills"] }
```
"""


def export(pack, out_dir: Path, *, ctx: ExportContext) -> ExportResult:
    """Compile the pack into a skills.sh repository layout."""
    skills_dir = out_dir / "skills"
    violations: list = []
    for skill in pack.skills:
        dest = skills_dir / skill.name
        problems = materialise_skill(pack, skill, dest,
                                     license_value=license_for(
                                         skill, ctx, "skills-sh"))
        violations.extend(problems)

    paths_file = {
        "$schema": "https://skills.sh/schemas/skills.sh.schema.json",
        "paths": ["./skills"],
    }
    (out_dir / "skills.sh.json").write_text(
        json.dumps(paths_file, indent=2) + "\n", encoding="utf-8")
    (out_dir / "README.md").write_text(README_MD, encoding="utf-8")

    violations.extend(post_validate(out_dir))
    files = tuple(iter_files(out_dir))
    skipped: Tuple[str, ...] = ()
    return ExportResult("skills-sh", out_dir, files,
                        tuple(violations), skipped)
