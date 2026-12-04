# -*- coding: utf-8 -*-
"""Canonical data model (SRS FR-CORE-1, FR-CORE-5; SDS listing 4).

The model layer is deliberately dumb, immutable data. Every rule about
what is valid lives in schema.py (and later lint.py) so that rules are
testable in isolation from file IO.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Mapping, Tuple


@dataclass(frozen=True)
class Skill:
    """One canonical skill directory, parsed (not yet validated).

    Attributes:
        name:        value of the frontmatter ``name`` field (raw).
        path:        absolute path of the skill directory.
        frontmatter: raw parsed YAML mapping (validated by schema.py).
        body:        the Markdown body, verbatim after the frontmatter.
        scripts:     sorted tuple of files in ``scripts/``.
        references:  sorted tuple of files in ``references/``.
        assets:      sorted tuple of files in ``assets/``.
    """

    name: str
    path: Path
    frontmatter: Mapping[str, Any]
    body: str
    scripts: Tuple[Path, ...] = ()
    references: Tuple[Path, ...] = ()
    assets: Tuple[Path, ...] = ()

    @property
    def skill_md(self) -> Path:
        return self.path / "SKILL.md"

    @property
    def relative_path(self) -> str:
        """Skill directory path relative to its parent (skills/) directory."""
        return self.path.name


@dataclass(frozen=True)
class KnowledgeFile:
    """One shared knowledge-base file under ``pack/knowledge/``."""

    path: Path

    @property
    def name(self) -> str:
        return self.path.name


@dataclass(frozen=True)
class SkillPack:
    """A loaded canonical pack: manifest plus skills plus knowledge base.

    ``manifest`` is the raw parsed ``manifest.yaml`` mapping; typed
    accessors live on the loader, not here, so the model stays a dumb
    snapshot (SDS 3.2 keeps the manifest schema in the manifest itself).
    """

    pack_dir: Path
    manifest: Mapping[str, Any]
    skills: Tuple[Skill, ...] = field(default=())
    knowledge: Tuple[KnowledgeFile, ...] = ()

    def skill(self, name: str) -> Skill:
        """Return the skill with ``name``; raise KeyError when absent."""
        for skill in self.skills:
            if skill.name == name:
                return skill
        raise KeyError(f"skill not found in pack: {name!r}")

    @property
    def skill_names(self) -> Tuple[str, ...]:
        return tuple(skill.name for skill in self.skills)
