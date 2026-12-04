# -*- coding: utf-8 -*-
"""Scaffold helper: `packforge init` (SRS FR-CLI-1; module M7).

Creates a minimal canonical pack that is immediately valid: one
skill with the canonical shape, a manifest with knowledge routing
wired, and the skill's own test file, so `packforge lint` and
`packforge test` run green on the scaffold before any content is
written.
"""
from __future__ import annotations

from pathlib import Path
from typing import Tuple

from .errors import PackforgeError
from .schema import NAME_PATTERN

MANIFEST_TEMPLATE = """\
pack: {pack}
version: 0.1.0
license: MIT
targets: [claude, skills-sh, clawhub, cursor]
models: [claude-sonnet]
skills:
  - name: {skill}
    version: 0.1.0
"""

SKILL_TEMPLATE = """\
---
name: {skill}
description: One sentence on what this skill does and when to use it.
license: MIT
metadata:
  version: 0.1.0
  pack: {pack}
---

## Overview
Write what the skill does for its user in one paragraph.

## When to use this skill
Write the trigger conditions and prerequisites.

## Instructions
1. Work through `references/{knowledge_file}` when you need the
   background knowledge.
2. Replace these sample steps with the real procedure.

## Output
Describe the artifact this skill produces and its exact shape.
"""

KNOWLEDGE_TEMPLATE = """\
# {knowledge_title}

Replace this file with the skill's reference knowledge. Keep facts
verifiable and date-stamped; shared knowledge lives under the pack's
knowledge/ directory and is routed into skills at build time.
"""

TEST_TEMPLATE = """\
skill: {skill}
checks:
  - type: body-sections
    required: [Overview, "When to use this skill", Instructions, Output]
"""


def scaffold_pack(pack_dir: Path, name: str = "my-skill-pack"
                  ) -> Tuple[Path, ...]:
    """Scaffold a new canonical pack at ``pack_dir`` (FR-CLI-1).

    Returns the created file paths. Refuses to overwrite a non-empty
    directory so an explicit mistake never destroys work.
    """
    pack_dir = Path(pack_dir)
    if pack_dir.exists() and any(pack_dir.iterdir()):
        raise PackforgeError(
            f"refusing to scaffold into non-empty directory: {pack_dir}",
            code="E000")
    if not NAME_PATTERN.match(name or ""):
        raise PackforgeError(
            f"pack name must be lowercase alphanumerics and hyphens: "
            f"{name!r}", code="E000")

    skill = name if len(name) <= 64 else "starter-skill"
    knowledge_file = "overview.md"

    files = (
        pack_dir / "manifest.yaml",
        pack_dir / "skills" / skill / "SKILL.md",
        pack_dir / "skills" / skill / "references" / knowledge_file,
        pack_dir / "tests" / f"{skill}.test.yaml",
    )
    pack_dir.mkdir(parents=True, exist_ok=True)
    (pack_dir / "skills" / skill / "references").mkdir(
        parents=True, exist_ok=True)
    (pack_dir / "tests").mkdir(parents=True, exist_ok=True)

    files[0].write_text(MANIFEST_TEMPLATE.format(
        pack=name, skill=skill), encoding="utf-8")
    files[1].write_text(SKILL_TEMPLATE.format(
        skill=skill, pack=name, knowledge_file=knowledge_file),
        encoding="utf-8")
    files[2].write_text(KNOWLEDGE_TEMPLATE.format(
        knowledge_title="Overview"), encoding="utf-8")
    files[3].write_text(TEST_TEMPLATE.format(skill=skill),
                        encoding="utf-8")
    return files
