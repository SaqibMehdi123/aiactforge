"""Unit tests for packforge.model (SRS FR-CORE-1; traceability: Table 17, FR-CORE)."""

from __future__ import annotations

from dataclasses import FrozenInstanceError
from pathlib import Path

import pytest

from packforge.model import KnowledgeFile, Skill, SkillPack


def make_skill(name="demo-a", **overrides):
    defaults = {
        "name": name,
        "path": Path("/tmp/pack/skills") / name,
        "frontmatter": {"name": name, "description": "A demo skill."},
        "body": "## Overview\nBody.\n",
        "scripts": (Path("/tmp/pack/skills") / name / "scripts" / "run.sh",),
        "references": (Path("/tmp/pack/skills") / name / "references" / "note.md",),
        "assets": (),
    }
    defaults.update(overrides)
    return Skill(**defaults)


class TestSkill:
    def test_holds_parsed_fields(self):
        skill = make_skill()
        assert skill.name == "demo-a"
        assert skill.frontmatter["description"] == "A demo skill."
        assert skill.body.startswith("## Overview")
        assert len(skill.scripts) == 1
        assert len(skill.references) == 1
        assert skill.assets == ()

    def test_skill_md_path(self):
        skill = make_skill()
        assert skill.skill_md == skill.path / "SKILL.md"

    def test_frozen_immutability(self):
        skill = make_skill()
        with pytest.raises(FrozenInstanceError):
            skill.name = "other"  # type: ignore[misc]

    def test_equality_by_value(self):
        assert make_skill() == make_skill()
        assert make_skill() != make_skill(name="demo-b")


class TestSkillPack:
    def _pack(self):
        return SkillPack(
            pack_dir=Path("/tmp/pack"),
            manifest={"pack": "demo", "version": "0.1.0"},
            skills=(make_skill("demo-a"), make_skill("demo-b")),
            knowledge=(KnowledgeFile(Path("/tmp/pack/knowledge/shared.md")),),
        )

    def test_skill_lookup(self):
        pack = self._pack()
        assert pack.skill("demo-a").name == "demo-a"
        assert pack.skill("demo-b").name == "demo-b"

    def test_skill_lookup_missing_raises_keyerror(self):
        pack = self._pack()
        with pytest.raises(KeyError):
            pack.skill("demo-z")

    def test_skill_names_ordered(self):
        assert self._pack().skill_names == ("demo-a", "demo-b")

    def test_knowledge_exposed(self):
        assert self._pack().knowledge[0].name == "shared.md"
