# -*- coding: utf-8 -*-
"""Exporter base: shared transform + post-validation (SDS listing 7, M4).

All four exporters share this module: copy skill folders, rewrite
SKILL.md frontmatter to the portable subset with per-target license
stamping (FR-EXPORT-7), materialise manifest-routed knowledge into the
skill's references/ directory (FR-EXPORT-5), and re-run the validator
over the written output (FR-EXPORT-6). The target-specific part of each
exporter is small by design.

Error code range: E5xx (see errors.py).
"""
from __future__ import annotations

import shutil
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import yaml

from ..errors import ExportError
from ..loader import load_skill_dir
from ..model import Skill, SkillPack
from ..schema import PORTABLE_FIELDS, validate_skill

#: ClawHub free-tier license stamp (FR-EXPORT-7, market research).
CLAWHUB_LICENSE = "MIT-0"

#: default license when neither skill nor manifest declares one.
DEFAULT_LICENSE = "proprietary"


@dataclass(frozen=True)
class ExportContext:
    """Per-build knobs resolved from the manifest (FR-EXPORT-7).

    Attributes:
        license_default: manifest license applied when a skill carries
            none of its own.
        free_subset: skill names allowed on the MIT-0 ClawHub build;
            ``None`` means every skill (no subset declared).
    """

    license_default: str = DEFAULT_LICENSE
    free_subset: Optional[Tuple[str, ...]] = None

    @classmethod
    def from_manifest(cls, manifest: Dict) -> "ExportContext":
        subset = manifest.get("clawhub_subset")
        if isinstance(subset, str):  # "all" or a single name
            names: Tuple[str, ...] = (subset,)
            subset = None if subset == "all" else names
        elif isinstance(subset, list) and all(
                isinstance(item, str) for item in subset):
            subset = tuple(subset)
        else:
            subset = None
        license_default = (manifest.get("license")
                           if isinstance(manifest.get("license"), str)
                           else DEFAULT_LICENSE)
        return cls(license_default=license_default, free_subset=subset)


@dataclass(frozen=True)
class ExportResult:
    """One target's export outcome (SDS listing 7)."""

    target: str
    root: Path
    files: Tuple[Path, ...] = ()
    violations: Tuple[str, ...] = ()
    skipped: Tuple[str, ...] = ()

    @property
    def file_count(self) -> int:
        return len(self.files)

    @property
    def ok(self) -> bool:
        return not self.violations

    def to_json(self) -> dict:
        return {"target": self.target, "root": str(self.root),
                "files": self.file_count,
                "violations": list(self.violations),
                "skipped": list(self.skipped)}


# ------------------------------------------------------------- helpers
def license_for(skill: Skill, ctx: ExportContext, target: str) -> str:
    """Per-target license resolution (FR-EXPORT-7)."""
    if target == "clawhub":
        return CLAWHUB_LICENSE
    own = skill.frontmatter.get("license")
    if isinstance(own, str) and own:
        return own
    return ctx.license_default


def render_skill_md(skill: Skill, license_value: str) -> str:
    """Rewrite SKILL.md: portable subset, stamped license, body verbatim."""
    fm: Dict[str, object] = {}
    for key in PORTABLE_FIELDS:
        if key == "license":
            fm[key] = license_value
            continue
        value = skill.frontmatter.get(key)
        if value is None or value == "" or value == {}:
            continue
        fm[key] = value
    front = yaml.safe_dump(fm, sort_keys=False, allow_unicode=True)
    return "---\n" + front + "---\n" + skill.body


def materialise_skill(pack: SkillPack, skill: Skill, dest: Path,
                       *, license_value: str) -> List[str]:
    """Copy one skill folder to ``dest`` with shared transforms applied.

    Returns the list of knowledge-routing problems found (each string
    already carries an E5xx code explanation); callers surface them as
    violations so one bad route fails the build without hiding the rest.
    """
    problems: List[str] = []
    # exporters own their destination: re-export over an existing tree
    # must produce a clean tree (idempotent builds), so reset first.
    if dest.exists():
        shutil.rmtree(dest)
    dest.mkdir(parents=True, exist_ok=True)

    # 1. copy the whole canonical bundle (sorted for determinism)
    for path in sorted(skill.path.rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(skill.path)
        if rel.as_posix() == "SKILL.md":
            continue
        target = dest.joinpath(*rel.parts)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, target)

    # 2. routed knowledge -> references/ (FR-EXPORT-5)
    for entry in pack.manifest.get("skills", []) or []:
        if not isinstance(entry, dict) or entry.get("name") != skill.name:
            continue
        for rel in entry.get("knowledge", []) or []:
            source = pack.pack_dir.joinpath(*Path(str(rel)).parts)
            if not source.is_file():
                problems.append(
                    f"E503: routed knowledge {str(rel)!r} for skill "
                    f"{skill.name!r} does not exist")
                continue
            target = dest / "references" / source.name
            if target.exists():
                problems.append(
                    f"E501: references/{source.name} already exists in "
                    f"skill {skill.name!r}; routed knowledge collides")
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, target)

    # 3. rewritten SKILL.md (portable subset, stamped license)
    (dest / "SKILL.md").write_text(
        render_skill_md(skill, license_value), encoding="utf-8")
    return problems


def post_validate(root: Path) -> Tuple[str, ...]:
    """FR-EXPORT-6: re-load and strictly validate every exported skill."""
    violations: List[str] = []
    for skill_md in sorted(root.rglob("SKILL.md")):
        try:
            skill = load_skill_dir(skill_md.parent)
        except Exception as exc:
            violations.append(
                f"E502: {skill_md} cannot be re-parsed: {exc}")
            continue
        for finding in validate_skill(skill, strict=True):
            violations.append(
                f"E502: {skill_md.parent.name}: {finding.code}: "
                f"{finding.detail}")
    return tuple(violations)
