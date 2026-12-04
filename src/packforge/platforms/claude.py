# -*- coding: utf-8 -*-
"""Claude target exporter (SRS FR-EXPORT-1; SDS table 3, module M4).

Emits, per skill, a self-contained folder copy under ``skills/`` plus a
ZIP whose root is the skill folder under ``zips/`` (the claude.ai upload
flow requires the archive root to be the skill folder), together with an
install guide covering Claude Code personal and project paths.
"""
from __future__ import annotations

from pathlib import Path
from typing import Tuple

from ..ziputil import iter_files, write_zip
from .base import ExportContext, ExportResult, license_for, materialise_skill

INSTALL_MD = """# Installing AI Act Kit skills on Claude

## Claude Code (personal, all projects)
Copy a skill folder into `~/.claude/skills/`:

```bash
mkdir -p ~/.claude/skills/<name>
cp -R skills/<name>/. ~/.claude/skills/<name>/
```

The skill then appears in Claude Code and is invoked when relevant, or
directly with `/skill-name`.

## Claude Code (project scoped)
Copy the folder into `.claude/skills/` inside the repository instead so
only this project sees it; check the result into version control so the
whole team shares it.

## claude.ai (web, Custom skills)
Open Settings -> Capabilities (or Customize) -> Skills -> Upload skill,
and upload the ZIP from `zips/<name>.zip`. Each archive's root is the
skill folder itself, exactly as claude.ai expects.

## Notes
* Scripts under `scripts/` keep their executable bit; if you cloned the
  repository, re-enable with `chmod +x skills/<name>/scripts/*`.
* Skills are markdown instructions plus optional resources; they need no
  runtime install.
* This distribution carries the pack's default license; the ClawHub
  build is the MIT-0 subset.
"""


def export(pack, out_dir: Path, *, ctx: ExportContext) -> ExportResult:
    """Compile the pack for the claude target into ``out_dir``."""
    skills_dir = out_dir / "skills"
    zips_dir = out_dir / "zips"
    violations: list = []
    for skill in pack.skills:
        dest = skills_dir / skill.name
        problems = materialise_skill(pack, skill, dest,
                                     license_value=license_for(
                                         skill, ctx, "claude"))
        violations.extend(problems)
        write_zip(zips_dir / f"{skill.name}.zip", dest,
                  arc_prefix=skill.name)

    (out_dir / "INSTALL.md").write_text(INSTALL_MD, encoding="utf-8")

    from .base import post_validate
    violations.extend(post_validate(out_dir))
    files = tuple(iter_files(out_dir))
    skipped: Tuple[str, ...] = ()
    return ExportResult("claude", out_dir, files,
                        tuple(violations), skipped)
