# -*- coding: utf-8 -*-
"""Integration test: fixture pack loads end to end (SDS Table 5, M1 row).

Loads the real on-disk fixture pack at tests/fixtures/packs/mini through
the public loader API and validates it through the public schema API:
the same path the exporters will later consume.
"""
from __future__ import annotations

from pathlib import Path

import pytest

from packforge.loader import load_pack
from packforge.schema import validate_pack

FIXTURES = Path(__file__).resolve().parent.parent / "fixtures" / "packs"
MINI = FIXTURES / "mini"


@pytest.mark.integration
class TestMiniPackLoading:
    def test_pack_loads_with_all_parts(self):
        pack = load_pack(MINI)
        assert pack.manifest["pack"] == "mini"
        assert pack.manifest["version"] == "0.1.0"
        assert pack.skill_names == ("demo-a", "demo-b")
        assert [k.name for k in pack.knowledge] == ["shared.md"]

    def test_skill_bundled_files_discovered(self):
        pack = load_pack(MINI)
        demo_a = pack.skill("demo-a")
        demo_b = pack.skill("demo-b")
        assert demo_a.references[0].name == "note.md"
        assert demo_b.scripts[0].name == "hello.sh"
        assert demo_a.assets == ()
        # body is verbatim: the fixture keeps one blank line after the
        # frontmatter delimiters, so strip only leading newlines.
        assert demo_a.body.lstrip("\n").startswith("## Overview")

    def test_manifest_knowledge_routing_resolves(self):
        pack = load_pack(MINI)
        routed = pack.manifest["skills"][0]["knowledge"]
        for rel in routed:
            assert (pack.pack_dir / rel).is_file(), rel

    def test_entire_pack_passes_strict_validation(self):
        pack = load_pack(MINI)
        assert validate_pack(pack, strict=True) == []

    def test_schema_and_loader_agree_on_skill_fields(self):
        pack = load_pack(MINI)
        for skill in pack.skills:
            assert skill.frontmatter["name"] == skill.name
            assert skill.frontmatter["name"] == skill.path.name


@pytest.mark.integration
class TestBrokenPackLoading:
    """The error fixture yields stable error codes (SDS M1 integration row)."""

    BROKEN = FIXTURES / "broken"

    def test_broken_pack_produces_expected_codes(self):
        pack = load_pack(self.BROKEN)
        codes = {f.code for f in validate_pack(pack, strict=True)}
        # bad-a: missing description, invalid name, unknown key
        assert "E201" in codes
        assert "E203" in codes
        assert "E208" in codes
        # bad-b: empty description, oversized compatibility, bad metadata
        assert "E205" in codes
        assert "E206" in codes
        assert "E207" in codes

    def test_findings_carry_the_offending_file(self):
        pack = load_pack(self.BROKEN)
        for finding in validate_pack(pack, strict=True):
            assert finding.file and finding.file.endswith("SKILL.md")
            assert finding.to_dict()["code"] == finding.code

    def test_broken_pack_is_not_clean_but_loads(self):
        """Loading must succeed; only validation flags the problems."""
        pack = load_pack(self.BROKEN)
        assert len(pack.skills) == 2
        assert validate_pack(pack, strict=True) != []
