# -*- coding: utf-8 -*-
"""Unit tests for the exporter base (SDS Table 5, M4 row).

Shared transform: portable-subset rewriting, per-target license
stamping, knowledge materialisation into references/ and the
post-validation pass over written output.
"""
from __future__ import annotations

from pathlib import Path

import yaml

from packforge.loader import load_pack
from packforge.platforms.base import (
    CLAWHUB_LICENSE, ExportContext, license_for, materialise_skill,
    post_validate, render_skill_md,
)

from packutil import make_pack, write_skill

CANONICAL_BODY = ("## Overview\nx\n\n## When to use this skill\nx\n\n"
                  "## Instructions\nx\n\n## Output\nx\n")


class TestExportContext:
    def test_from_manifest_defaults(self):
        ctx = ExportContext.from_manifest({"license": "proprietary"})
        assert ctx.license_default == "proprietary"
        assert ctx.free_subset is None

    def test_from_manifest_free_subset_list(self):
        ctx = ExportContext.from_manifest(
            {"license": "proprietary", "clawhub_subset": ["alpha", "beta"]})
        assert ctx.free_subset == ("alpha", "beta")

    def test_from_manifest_subset_all_means_every_skill(self):
        ctx = ExportContext.from_manifest(
            {"license": "proprietary", "clawhub_subset": "all"})
        assert ctx.free_subset is None

    def test_from_manifest_invalid_subset_is_ignored(self):
        ctx = ExportContext.from_manifest({"clawhub_subset": [3, 4]})
        assert ctx.free_subset is None


class TestLicenseResolution:
    def test_clawhub_always_gets_mit0(self, tmp_path):
        root = make_pack(tmp_path)
        pack = load_pack(root)
        skill = pack.skills[0]
        assert license_for(skill, ExportContext("proprietary"),
                           "clawhub") == "MIT-0"

    def test_skill_own_license_wins_over_manifest(self, tmp_path):
        root = make_pack(tmp_path)
        write_skill(root, "sample-skill",
                    frontmatter={"name": "sample-skill",
                                 "description": "d", "license": "MIT"},
                    body=CANONICAL_BODY)
        pack = load_pack(root)
        assert license_for(pack.skills[0], ExportContext("proprietary"),
                           "claude") == "MIT"

    def test_manifest_default_applies_without_own_license(self, tmp_path):
        root = make_pack(tmp_path)
        write_skill(root, "sample-skill",
                    frontmatter={"name": "sample-skill",
                                 "description": "d"},
                    body=CANONICAL_BODY)
        pack = load_pack(root)
        assert license_for(pack.skills[0], ExportContext("proprietary"),
                           "claude") == "proprietary"


class TestRenderSkillMd:
    def test_strips_non_portable_keys(self, tmp_path):
        root = make_pack(tmp_path)
        write_skill(root, "sample-skill",
                    frontmatter={"name": "sample-skill",
                                 "description": "d",
                                 "when_to_use": "never"},
                    body=CANONICAL_BODY)
        pack = load_pack(root)
        rendered = render_skill_md(pack.skills[0], "MIT")
        frontmatter = yaml.safe_load(rendered.split("---")[1])
        assert "when_to_use" not in frontmatter
        assert frontmatter["name"] == "sample-skill"

    def test_license_is_stamped(self, tmp_path):
        root = make_pack(tmp_path)
        pack = load_pack(root)
        frontmatter = yaml.safe_load(
            render_skill_md(pack.skills[0], CLAWHUB_LICENSE)
            .split("---")[1])
        assert frontmatter["license"] == "MIT-0"

    def test_body_is_preserved_verbatim(self, tmp_path):
        root = make_pack(tmp_path, skill_body="## Overview\ncustom\n\n"
                                              "## When to use this skill\nx"
                                              "\n\n## Instructions\nx\n\n"
                                              "## Output\nx\n")
        pack = load_pack(root)
        rendered = render_skill_md(pack.skills[0], "MIT")
        body = rendered.split("---\n", 2)[2]
        assert body == pack.skills[0].body

    def test_empty_optional_fields_are_omitted(self, tmp_path):
        root = make_pack(tmp_path)
        pack = load_pack(root)
        rendered = render_skill_md(pack.skills[0], "MIT")
        frontmatter = yaml.safe_load(rendered.split("---")[1])
        assert set(frontmatter) == {"name", "description", "license"}


class TestMaterialiseSkill:
    def test_bundle_files_are_copied(self, tmp_path):
        root = make_pack(tmp_path)
        write_skill(root, "sample-skill",
                    body=CANONICAL_BODY,
                    scripts=[("run.sh", "#!/bin/sh\nexit 0\n")],
                    references=[("note.md", "note\n")])
        pack = load_pack(root)
        dest = tmp_path / "out" / "sample-skill"
        problems = materialise_skill(pack, pack.skills[0], dest,
                                     license_value="MIT")
        assert problems == []
        assert (dest / "scripts" / "run.sh").is_file()
        assert (dest / "references" / "note.md").is_file()
        assert (dest / "SKILL.md").is_file()

    def test_routed_knowledge_lands_in_references(self, tmp_path):
        root = make_pack(tmp_path, knowledge=["shared.md"],
                         route_knowledge=["knowledge/shared.md"])
        pack = load_pack(root)
        dest = tmp_path / "out" / "sample-skill"
        problems = materialise_skill(pack, pack.skills[0], dest,
                                     license_value="MIT")
        assert problems == []
        assert (dest / "references" / "shared.md").is_file()
        assert (dest / "references" / "shared.md").read_text() == \
            "# shared.md\nshared knowledge.\n"

    def test_collision_is_reported_e501(self, tmp_path):
        root = make_pack(tmp_path, knowledge=["note.md"],
                         route_knowledge=["knowledge/note.md"])
        write_skill(root, "sample-skill", body=CANONICAL_BODY,
                    references=[("note.md", "existing\n")])
        pack = load_pack(root)
        dest = tmp_path / "out" / "sample-skill"
        problems = materialise_skill(pack, pack.skills[0], dest,
                                     license_value="MIT")
        assert any("E501" in p for p in problems)

    def test_missing_route_is_reported_e503(self, tmp_path):
        root = make_pack(tmp_path, route_knowledge=["knowledge/ghost.md"])
        pack = load_pack(root, strict_knowledge=False)
        dest = tmp_path / "out" / "sample-skill"
        problems = materialise_skill(pack, pack.skills[0], dest,
                                     license_value="MIT")
        assert any("E503" in p for p in problems)

    def test_executable_bit_is_preserved(self, tmp_path):
        root = make_pack(tmp_path)
        script = root / "skills" / "sample-skill" / "scripts" / "run.sh"
        script.parent.mkdir(parents=True, exist_ok=True)
        script.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
        script.chmod(0o755)
        pack = load_pack(root)
        dest = tmp_path / "out" / "sample-skill"
        materialise_skill(pack, pack.skills[0], dest, license_value="MIT")
        import os
        assert os.access(dest / "scripts" / "run.sh", os.X_OK)


class TestPostValidate:
    def test_clean_output_has_no_violations(self, tmp_path):
        root = make_pack(tmp_path, knowledge=["shared.md"],
                         route_knowledge=["knowledge/shared.md"])
        pack = load_pack(root)
        out = tmp_path / "out"
        materialise_skill(pack, pack.skills[0], out / "sample-skill",
                          license_value="MIT")
        assert post_validate(out) == ()

    def test_broken_output_is_flagged(self, tmp_path):
        bad = tmp_path / "out" / "bad-skill"
        bad.mkdir(parents=True)
        (bad / "SKILL.md").write_text(
            "---\nname: other-name\ndescription: ok\n---\n## Overview\nx\n",
            encoding="utf-8")
        violations = post_validate(tmp_path / "out")
        assert violations and "E502" in violations[0]
        assert "other-name" in violations[0]
