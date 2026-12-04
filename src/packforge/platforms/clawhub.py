# -*- coding: utf-8 -*-
"""ClawHub target exporter (SRS FR-EXPORT-3, FR-EXPORT-7; SDS table 3).

Emits a publishable package per free-subset skill: ``<name>/`` with a
MIT-0 stamped SKILL.md plus a ``skill-card.md``, an npm-safe slug equal
to the skill name, the publish command hint, and the MIT-0 registry
notice. Only the manifest's declared free subset ships here; paid
skills never enter this tree.
"""
from __future__ import annotations

from pathlib import Path
from typing import Tuple

from ..errors import ExportError
from ..ziputil import iter_files
from .base import (CLAWHUB_LICENSE, ExportContext, ExportResult,
                   materialise_skill, post_validate)

PUBLISH_MD = """# Publishing the ClawHub free subset

Every skill in this directory is part of the free subset and is licensed
**{license}**. Publishing to ClawHub (https://clawhub.ai) accepts that
license for the registry: anyone may use, modify and redistribute these
skills, including commercially.

Install the ClawHub CLI once:

```bash
npm i -g clawhub
clawhub login
```

Publish each skill from this directory (slug equals the skill name; the
registry caps bundles at 50 MB per skill):

```bash
{commands}
```

Skills appear on ClawHub searchable by description; install from an
OpenClaw workspace with `openclaw skills install @<owner>/<slug>`.

This is the free subset of AI Act Kit: the skills here are deliberately
self-contained and require nothing beyond a coding agent. The paid
distribution (all ten interlocked skills, knowledge base and toolchain)
ships through the seller's channel under the pack's proprietary
license.
"""


def _skill_card(skill) -> str:
    description = str(skill.frontmatter.get("description", "")).strip()
    version = ""
    metadata = skill.frontmatter.get("metadata") or {}
    if isinstance(metadata, dict) and isinstance(metadata.get("version"),
                                                 str):
        version = metadata["version"]
    card = ["# " + skill.name.replace("-", " ").title(),
            "",
            f"> {description}",
            "",
            f"- **Slug:** `{skill.name}`",
            f"- **License:** {CLAWHUB_LICENSE} (ClawHub registry terms)",
            ]
    if version:
        card.append(f"- **Version:** {version}")
    card += ["",
             "## What it does", "",
             "Read the full instructions in `SKILL.md` in this folder; "
             "supporting files are bundled so the skill is "
             "self-contained.",
             "", "## Install", "",
             "```bash", "clawhub install @<owner>/" + skill.name, "```",
             "", "Published under the ClawHub MIT-0 terms: free to use, "
             "modify and redistribute, including commercially."]
    return "\n".join(card) + "\n"


def export(pack, out_dir: Path, *, ctx: ExportContext) -> ExportResult:
    """Compile the MIT-0 free subset into a ClawHub-publishable tree."""
    subset = ctx.free_subset
    if subset is None:
        subset = tuple(skill.name for skill in pack.skills)
    known = {skill.name for skill in pack.skills}
    for name in subset:
        if name not in known:
            raise ExportError(
                f"clawhub_subset names skill {name!r} but it does not "
                "exist in the pack", code="E503")

    violations: list = []
    skipped: list = []
    commands: list = []
    for skill in pack.skills:
        if skill.name not in subset:
            skipped.append(f"{skill.name} (outside clawhub_subset)")
            continue
        dest = out_dir / skill.name
        problems = materialise_skill(pack, skill, dest,
                                     license_value=CLAWHUB_LICENSE)
        violations.extend(problems)
        (dest / "skill-card.md").write_text(_skill_card(skill),
                                            encoding="utf-8")
        version = "1.0.0"
        metadata = skill.frontmatter.get("metadata") or {}
        if isinstance(metadata, dict) and isinstance(metadata.get("version"),
                                                     str):
            version = metadata["version"]
        commands.append(
            f"clawhub skill publish ./{skill.name} "
            f"--slug {skill.name} --version {version}")

    (out_dir / "PUBLISH.md").write_text(
        PUBLISH_MD.format(license=CLAWHUB_LICENSE,
                          commands="\n".join(commands)),
        encoding="utf-8")

    violations.extend(post_validate(out_dir))
    files = tuple(iter_files(out_dir))
    return ExportResult("clawhub", out_dir, files,
                        tuple(violations), tuple(skipped))
