# -*- coding: utf-8 -*-
"""Integration tests: the real AI Act Kit pack passes lint and its own
suites (SDS Table 5, M6 row).

M6 is the pack content itself: ten skills and the knowledge base
passing the same gates any third party's pack would, which is the
product's own proof of concept. The test also asserts the FR-CONTENT
shape: ten skills, per-skill test files, routed knowledge, and the
free subset for ClawHub.
"""
from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from packforge.loader import load_pack
from packforge.lint import run_lint
from packforge.platforms import build_targets
from packforge.testing import run_tests

PACK = Path(__file__).resolve().parents[2] / "pack"

EXPECTED_SKILLS = (
    "ai-act-inventory",
    "ai-act-ban-check",
    "ai-act-risk-classifier",
    "ai-act-obligation-mapper",
    "ai-act-technical-docs",
    "ai-act-logging-transparency",
    "ai-act-conformity-route",
    "ai-act-fria",
    "ai-act-gpai",
    "ai-act-deadline-navigator",
)


@pytest.mark.integration
class TestPackContentShape:
    def test_ten_skills_present_and_declared(self):
        pack = load_pack(PACK)
        assert set(pack.skill_names) == set(EXPECTED_SKILLS)
        assert len(pack.skills) == 10
        manifest_names = [entry["name"] for entry in
                         pack.manifest["skills"]]
        assert set(manifest_names) == set(EXPECTED_SKILLS)
        assert len(manifest_names) == 10

    def test_every_skill_ships_a_test_file(self):
        for name in EXPECTED_SKILLS:
            assert (PACK / "tests" / f"{name}.test.yaml").is_file(), name

    def test_every_skill_script_is_executable_or_shebanged(self):
        pack = load_pack(PACK)
        import os
        for skill in pack.skills:
            for script in skill.scripts:
                head = script.read_bytes()[:2]
                assert head == b"#!" or os.access(script, os.X_OK), \
                    f"{script} lacks shebang and exec bit"

    def test_manifest_routes_knowledge_that_exists(self):
        pack = load_pack(PACK)
        routed = 0
        for entry in pack.manifest["skills"]:
            for rel in entry.get("knowledge", []):
                assert (PACK / rel).is_file(), rel
                routed += 1
        assert routed >= 10  # every skill routes at least one file

    def test_free_subset_declared_for_clawhub(self):
        pack = load_pack(PACK)
        subset = pack.manifest.get("clawhub_subset")
        assert isinstance(subset, list) and len(subset) == 2
        assert set(subset) <= set(EXPECTED_SKILLS)

    def test_pack_and_skill_versions_are_semver(self):
        from packforge.packaging import SEMVER_RE
        pack = load_pack(PACK)
        assert SEMVER_RE.match(str(pack.manifest["version"]))
        for entry in pack.manifest["skills"]:
            assert SEMVER_RE.match(str(entry["version"]))


@pytest.mark.integration
class TestPackContentGates:
    def test_real_pack_lints_clean(self):
        pack = load_pack(PACK, strict_knowledge=False)
        findings = run_lint(pack)
        assert findings == [], [f.code + f.detail for f in findings]

    def test_real_pack_own_suites_all_pass(self):
        report = run_tests(load_pack(PACK))
        assert report.passed
        assert report.summary == {"passed": 30, "failed": 0,
                                  "skipped": 0}

    def test_real_pack_builds_every_target(self, tmp_path):
        outcome = build_targets(load_pack(PACK), "all", tmp_path)
        assert outcome.ok
        # knowledge routing materialises into every target
        for target in ("claude", "skills-sh", "clawhub", "cursor"):
            shared = list((tmp_path / target).rglob("deadlines-timeline.md"))
            assert shared, f"{target} misses routed knowledge"

    def test_clawhub_tree_contains_only_the_free_subset(self, tmp_path):
        outcome = build_targets(load_pack(PACK), "clawhub", tmp_path)
        result = outcome.results[0]
        assert len(result.skipped) == 8
        shipped = {p.parent.name for p in
                   (tmp_path / "clawhub").rglob("SKILL.md")}
        assert shipped == {"ai-act-ban-check",
                           "ai-act-deadline-navigator"}

    def test_timeline_reflects_the_digital_omnibus_dates(self):
        text = (PACK / "knowledge" / "deadlines-timeline.md") \
            .read_text(encoding="utf-8")
        # post-Omnibus high-risk dates, verified against Reg. (EU) 2026/1744
        assert "2027-12-02" in text      # Annex III
        assert "2028-08-02" in text      # Annex I products
        assert "2026-08-02" in text      # general application
        assert "2026/1744" in text      # the amending regulation

    def test_penalty_knowledge_matches_article_99(self):
        text = (PACK / "knowledge" / "penalties-scale.md") \
            .read_text(encoding="utf-8")
        assert "35,000,000" in text
        assert "7%" in text
        assert "15,000,000" in text
        assert "3%" in text
        assert "7,500,000" in text
        assert "1%" in text
