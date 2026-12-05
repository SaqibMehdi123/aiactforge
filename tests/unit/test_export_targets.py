"""Unit tests for the per-target exporters (SDS Table 5, M4 row).

Tree shape, license stamping, per-target artifacts and the strict
re-validation of every emitted SKILL.md, one file per platform.
"""

from __future__ import annotations

import zipfile
from pathlib import Path

import yaml
from packutil import make_pack, write_skill

from packforge.loader import load_pack
from packforge.platforms import build_targets


def _build(tmp_path: Path, target: str, manifest=None):
    root = (
        make_pack(tmp_path / "pack", manifest=manifest)
        if manifest
        else make_pack(tmp_path / "pack")
    )
    pack = load_pack(root)
    dist = tmp_path / "dist"
    outcome = build_targets(pack, target, dist)
    return outcome, dist


class TestClaudeTarget:
    def test_tree_shape_matches_table_3(self, tmp_path):
        outcome, dist = _build(tmp_path, "claude")
        result = outcome.results[0]
        assert result.target == "claude"
        assert (dist / "claude/skills/sample-skill/SKILL.md").is_file()
        assert (dist / "claude/zips/sample-skill.zip").is_file()
        assert (dist / "claude/INSTALL.md").is_file()

    def test_zip_root_is_the_skill_folder(self, tmp_path):
        _, dist = _build(tmp_path, "claude")
        with zipfile.ZipFile(dist / "claude/zips/sample-skill.zip") as zf:
            names = zf.namelist()
        assert names == ["sample-skill/SKILL.md"]

    def test_install_guide_covers_all_three_flows(self, tmp_path):
        _, dist = _build(tmp_path, "claude")
        text = (dist / "claude/INSTALL.md").read_text(encoding="utf-8")
        assert "~/.claude/skills/" in text
        assert ".claude/skills/" in text
        assert "zips/<name>.zip" in text

    def test_license_comes_from_manifest_default(self, tmp_path):
        _, dist = _build(tmp_path, "claude")
        frontmatter = yaml.safe_load(
            (dist / "claude/skills/sample-skill/SKILL.md")
            .read_text(encoding="utf-8")
            .split("---")[1]
        )
        assert frontmatter["license"] == "MIT"

    def test_routed_knowledge_is_materialised(self, tmp_path):
        root = make_pack(
            tmp_path / "pack",
            knowledge=["shared.md"],
            route_knowledge=["knowledge/shared.md"],
        )
        pack = load_pack(root)
        dist = tmp_path / "dist"
        build_targets(pack, "claude", dist)
        assert (dist / "claude/skills/sample-skill/references/shared.md").is_file()

    def test_zip_is_deterministic(self, tmp_path):
        _, dist = _build(tmp_path, "claude")
        first = (dist / "claude/zips/sample-skill.zip").read_bytes()
        _, dist2 = _build(tmp_path / "again", "claude")
        second = (dist2 / "claude/zips/sample-skill.zip").read_bytes()
        assert first == second


class TestSkillsShTarget:
    def test_repo_layout_with_paths_file(self, tmp_path):
        _, dist = _build(tmp_path, "skills-sh")
        assert (dist / "skills-sh/skills/sample-skill/SKILL.md").is_file()
        paths_file = dist / "skills-sh/skills.sh.json"
        assert paths_file.is_file()
        import json

        payload = json.loads(paths_file.read_text(encoding="utf-8"))
        assert payload["$schema"] == "https://skills.sh/schemas/skills.sh.schema.json"
        assert payload["paths"] == ["./skills"]

    def test_readme_documents_npx_flow(self, tmp_path):
        _, dist = _build(tmp_path, "skills-sh")
        text = (dist / "skills-sh/README.md").read_text(encoding="utf-8")
        assert "npx skills add" in text
        assert "three-level" in text

    def test_emitted_skill_files_pass_strict_validation(self, tmp_path):
        outcome, _ = _build(tmp_path, "skills-sh")
        assert outcome.ok
        assert outcome.results[0].violations == ()


class TestClawHubTarget:
    def test_free_subset_only_is_exported(self, tmp_path):
        manifest = {
            "pack": "sample",
            "version": "0.1.0",
            "license": "proprietary",
            "targets": ["claude", "skills-sh", "clawhub", "cursor"],
            "skills": [{"name": "sample-skill", "version": "0.1.0"}],
            "clawhub_subset": ["sample-skill"],
        }
        root = make_pack(tmp_path / "pack", manifest=manifest)
        write_skill(root, "paid-skill")
        pack = load_pack(root)
        dist = tmp_path / "dist"
        outcome = build_targets(pack, "clawhub", dist)
        result = outcome.results[0]
        assert (dist / "clawhub/sample-skill/SKILL.md").is_file()
        assert not (dist / "clawhub/paid-skill").exists()
        assert result.skipped == ("paid-skill (outside clawhub_subset)",)

    def test_license_is_stamped_mit0(self, tmp_path):
        _, dist = _build(tmp_path, "clawhub")
        frontmatter = yaml.safe_load(
            (dist / "clawhub/sample-skill/SKILL.md")
            .read_text(encoding="utf-8")
            .split("---")[1]
        )
        assert frontmatter["license"] == "MIT-0"

    def test_skill_card_and_publish_hints(self, tmp_path):
        _, dist = _build(tmp_path, "clawhub")
        card = dist / "clawhub/sample-skill/skill-card.md"
        assert card.is_file()
        publish = (dist / "clawhub/PUBLISH.md").read_text(encoding="utf-8")
        assert "clawhub skill publish ./sample-skill" in publish
        assert "MIT-0" in publish
        assert "npm i -g clawhub" in publish

    def test_unknown_subset_name_refuses_e503(self, tmp_path):
        manifest = {
            "pack": "sample",
            "version": "0.1.0",
            "license": "proprietary",
            "skills": [{"name": "sample-skill", "version": "0.1.0"}],
            "clawhub_subset": ["ghost-skill"],
        }
        root = make_pack(tmp_path / "pack", manifest=manifest)
        pack = load_pack(root)
        import pytest

        from packforge.errors import ExportError

        with pytest.raises(ExportError) as exc:
            build_targets(pack, "clawhub", tmp_path / "dist")
        assert exc.value.code == "E503"


class TestCursorTarget:
    def test_rule_and_native_copies_exist(self, tmp_path):
        _, dist = _build(tmp_path, "cursor")
        assert (dist / "cursor/.cursor/rules/sample-skill.mdc").is_file()
        assert (dist / "cursor/.cursor/skills/sample-skill/SKILL.md").is_file()
        assert (dist / "cursor/.agents/skills/sample-skill/SKILL.md").is_file()
        assert (dist / "cursor/INSTALL.md").is_file()

    def test_rule_frontmatter_shape(self, tmp_path):
        _, dist = _build(tmp_path, "cursor")
        mdc = (dist / "cursor/.cursor/rules/sample-skill.mdc").read_text(
            encoding="utf-8"
        )
        frontmatter = yaml.safe_load(mdc.split("---")[1])
        assert frontmatter["alwaysApply"] is False
        assert "description" in frontmatter
        assert "globs" in frontmatter
        assert ".cursor/skills/sample-skill/SKILL.md" in mdc

    def test_rule_description_is_single_line(self, tmp_path):
        _, dist = _build(tmp_path, "cursor")
        mdc = (dist / "cursor/.cursor/rules/sample-skill.mdc").read_text(
            encoding="utf-8"
        )
        description = yaml.safe_load(mdc.split("---")[1])["description"]
        assert "\n" not in str(description)

    def test_both_native_copies_validate(self, tmp_path):
        outcome, _ = _build(tmp_path, "cursor")
        assert outcome.ok


class TestBuildTargets:
    def test_all_builds_four_target_trees(self, tmp_path):
        outcome, dist = _build(tmp_path, "all")
        assert len(outcome.results) == 4
        for target in ("claude", "skills-sh", "clawhub", "cursor"):
            assert (dist / target).is_dir()
        assert outcome.ok

    def test_unknown_target_raises(self, tmp_path):
        root = make_pack(tmp_path / "pack")
        pack = load_pack(root)
        import pytest

        from packforge.errors import ExportError

        with pytest.raises(ExportError):
            build_targets(pack, "vscode", tmp_path / "dist")

    def test_invalid_pack_is_refused_e500(self, tmp_path):
        root = make_pack(tmp_path / "pack")
        write_skill(
            root,
            "sample-skill",
            frontmatter={"name": "sample-skill"},  # no description
            body="## Overview\nx\n",
        )
        pack = load_pack(root)
        import pytest

        from packforge.errors import ExportError

        with pytest.raises(ExportError) as exc:
            build_targets(pack, "all", tmp_path / "dist")
        assert exc.value.code == "E500"


class TestIdempotentRebuild:
    """Regression: re-exporting into an existing dist tree stays clean."""

    def test_rebuild_over_existing_tree_has_no_collisions(self, tmp_path):
        root = make_pack(
            tmp_path / "pack",
            knowledge=["shared.md"],
            route_knowledge=["knowledge/shared.md"],
        )
        pack = load_pack(root)
        dist = tmp_path / "dist"
        first = build_targets(pack, "all", dist)
        assert first.ok
        second = build_targets(pack, "all", dist)
        assert second.ok
        assert all(r.violations == () for r in second.results)

    def test_removed_skill_leaves_no_stale_folder(self, tmp_path):
        root = make_pack(tmp_path / "pack", extra_skills=["extra-skill"])
        pack = load_pack(root)
        dist = tmp_path / "dist"
        build_targets(pack, "claude", dist)
        assert (dist / "claude" / "skills" / "extra-skill").is_dir()
        import shutil

        shutil.rmtree(root / "skills" / "extra-skill")
        pack = load_pack(root)
        build_targets(pack, "claude", dist)
        assert not (dist / "claude" / "skills" / "extra-skill").exists()
