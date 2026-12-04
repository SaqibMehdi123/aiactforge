# -*- coding: utf-8 -*-
"""Unit tests for the lint engine (SDS Table 5, M2 row).

Every registered check is pinned to both polarities: a violating pack
that must produce the finding's code, and a clean pack that must not.
Codes are asserted literally because they are the public contract.
"""
from __future__ import annotations

from pathlib import Path

import yaml

from packforge.loader import load_pack
from packforge.lint import (
    CHECKS, BUNDLE_LIMIT_BYTES, Finding, run_lint, has_errors,
)

from packutil import make_pack, write_skill

ERR = "error"
WARN = "warning"


def codes(findings):
    return [f.code for f in findings]


def load(root: Path, strict_knowledge: bool = True):
    return load_pack(root, strict_knowledge=strict_knowledge)


class TestRegistry:
    def test_registry_contains_every_sds_check(self):
        expected = {"structure", "frontmatter", "body-sections",
                    "one-level-refs", "scripts-executable", "bundle-size",
                    "placeholders", "secrets", "unique-names",
                    "manifest-resolution", "knowledge-routing"}
        assert set(CHECKS) == expected

    def test_clean_pack_lints_with_zero_findings(self, tmp_path):
        root = make_pack(tmp_path, knowledge=["shared.md"])
        assert run_lint(load(root)) == []

    def test_run_lint_output_order_is_deterministic(self, tmp_path):
        root = make_pack(tmp_path,
                         skill_body="## Overview\nTODO x\n\n"
                                    "## When to use this skill\nTBD y\n\n"
                                    "## Instructions\n\n## Output\n")
        first = [f.code for f in run_lint(load(root))]
        second = [f.code for f in run_lint(load(root))]
        assert first == second
        assert first.count("E350") == 2
        keys = [(f.file, f.code, f.line or 0) for f in run_lint(load(root))]
        assert keys == sorted(keys)


class TestStructure:
    def test_skill_dir_without_skill_md_is_flagged_e300(self, tmp_path):
        root = make_pack(tmp_path)
        (root / "skills" / "ghost").mkdir()
        findings = run_lint(load(root))
        assert "E300" in codes(findings)
        e300 = [f for f in findings if f.code == "E300"][0]
        assert "ghost" in e300.detail

    def test_references_existing_but_being_a_file_is_flagged_e301(
            self, tmp_path):
        root = make_pack(tmp_path)
        (root / "skills" / "sample-skill" / "references").write_text(
            "not a dir", encoding="utf-8")
        assert "E301" in codes(run_lint(load(root)))


class TestFrontmatterAggregation:
    def test_schema_findings_flow_into_lint_with_e2xx_codes(self, tmp_path):
        root = make_pack(tmp_path)
        write_skill(root, "sample-skill",
                    frontmatter={"name": "sample-skill", "description": ""},
                    body="## Overview\nx\n\n## When to use this skill\nx\n"
                         "\n## Instructions\nx\n\n## Output\nx\n")
        findings = run_lint(load(root))
        assert "E205" in codes(findings)

    def test_strict_off_drops_unknown_key_findings(self, tmp_path):
        root = make_pack(tmp_path)
        write_skill(root, "sample-skill",
                    frontmatter={"name": "sample-skill",
                                 "description": "ok",
                                 "when_to_use": "never"},
                    body="## Overview\nx\n\n## When to use this skill\nx\n"
                         "\n## Instructions\nx\n\n## Output\nx\n")
        strict_findings = run_lint(load(root), strict=True)
        loose_findings = run_lint(load(root), strict=False)
        assert "E208" in codes(strict_findings)
        assert "E208" not in codes(loose_findings)


class TestBodySections:
    def test_missing_required_section_is_flagged_e310(self, tmp_path):
        root = make_pack(tmp_path,
                         skill_body="## Overview\nOnly overview.\n")
        findings = run_lint(load(root))
        missing = [f for f in findings if f.code == "E310"]
        assert {f.detail.split("'")[1] for f in missing} == {
            "When to use this skill", "Instructions", "Output"}

    def test_all_canonical_sections_present_is_clean(self, tmp_path):
        root = make_pack(tmp_path,
                         skill_body="## Overview\na\n\n"
                                    "## When to use this skill\nb\n\n"
                                    "## Instructions\nc\n\n## Output\nd\n")
        assert run_lint(load(root)) == []


class TestOneLevelRefs:
    def test_nested_reference_directory_is_flagged_e320(self, tmp_path):
        root = make_pack(tmp_path)
        deep = root / "skills" / "sample-skill" / "references" / "nested"
        deep.mkdir(parents=True)
        (deep / "file.md").write_text("x", encoding="utf-8")
        assert "E320" in codes(run_lint(load(root)))

    def test_deep_path_mention_in_body_is_flagged_e321(self, tmp_path):
        root = make_pack(tmp_path,
                         skill_body="## Overview\nSee references/deep/"
                                    "file.md for details.\n\n"
                                    "## When to use this skill\nx\n\n"
                                    "## Instructions\nx\n\n## Output\nx\n")
        assert "E321" in codes(run_lint(load(root)))

    def test_body_reference_to_missing_file_is_flagged_e322(self, tmp_path):
        root = make_pack(tmp_path,
                         skill_body="## Overview\nRun scripts/missing.py"
                                    " first.\n\n"
                                    "## When to use this skill\nx\n\n"
                                    "## Instructions\nx\n\n## Output\nx\n")
        assert "E322" in codes(run_lint(load(root)))

    def test_existing_one_level_reference_is_clean(self, tmp_path):
        root = make_pack(tmp_path)
        write_skill(
            root, "sample-skill",
            body="## Overview\nRead references/note.md and run "
                 "scripts/run.sh.\n\n## When to use this skill\nx\n\n"
                 "## Instructions\nx\n\n## Output\nx\n",
            scripts=[("run.sh", "#!/bin/sh\nexit 0\n")],
            references=[("note.md", "note\n")])
        assert run_lint(load(root)) == []


class TestScriptsExecutable:
    def test_script_without_shebang_and_exec_bit_is_flagged_e330(
            self, tmp_path):
        root = make_pack(tmp_path)
        write_skill(root, "sample-skill", scripts=[("noop.sh", "exit 0\n")])
        # freshly written files are not executable
        findings = run_lint(load(root))
        assert "E330" in codes(findings)

    def test_script_with_shebang_only_is_clean(self, tmp_path):
        root = make_pack(tmp_path)
        write_skill(root, "sample-skill",
                    scripts=[("noop.sh", "#!/bin/sh\nexit 0\n")])
        assert run_lint(load(root)) == []


class TestBundleSize:
    def test_bundle_over_limit_is_a_warning_e340(self, tmp_path,
                                                 monkeypatch):
        import packforge.lint as lintmod
        monkeypatch.setattr(lintmod, "BUNDLE_LIMIT_BYTES", 10)
        root = make_pack(tmp_path)
        blob = root / "skills" / "sample-skill" / "assets" / "blob.bin"
        blob.parent.mkdir(parents=True, exist_ok=True)
        blob.write_bytes(b"0" * 64)
        findings = run_lint(load(root))
        e340 = [f for f in findings if f.code == "E340"]
        assert e340 and e340[0].severity == WARN

    def test_oversized_body_is_a_warning_e341(self, tmp_path):
        long_body = "## Overview\n" + "\n".join(f"line {i}" for i in range(600))
        root = make_pack(tmp_path, skill_body=long_body + "\n")
        findings = run_lint(load(root))
        e341 = [f for f in findings if f.code == "E341"]
        assert e341 and e341[0].severity == WARN


class TestPlaceholders:
    def test_todo_marker_in_body_is_flagged_e350(self, tmp_path):
        root = make_pack(tmp_path,
                         skill_body="## Overview\nTODO: finish this skill."
                                    "\n\n## When to use this skill\nx\n\n"
                                    "## Instructions\nFIXME later\n\n"
                                    "## Output\nx\n")
        findings = run_lint(load(root))
        e350 = [f for f in findings if f.code == "E350"]
        assert len(e350) == 2
        assert e350[0].severity == ERR
        assert e350[0].line is not None
        assert "TODO" in e350[0].detail

    def test_placeholder_in_knowledge_file_is_flagged(self, tmp_path):
        root = make_pack(tmp_path, knowledge=[("notes.md",
                                               "# notes\nlorem ipsum here\n")])
        assert "E350" in codes(run_lint(load(root)))

    def test_clean_content_has_no_placeholder_findings(self, tmp_path):
        root = make_pack(tmp_path, knowledge=["shared.md"])
        assert "E350" not in codes(run_lint(load(root)))


class TestSecrets:
    def test_secret_shaped_string_is_flagged_e351(self, tmp_path):
        root = make_pack(tmp_path, knowledge=[
            ("creds.md", "# guide\ntoken: ZXhhbXBsZTEyMzQ1Njc4OTA=\n")])
        assert "E351" in codes(run_lint(load(root)))

    def test_openai_style_key_is_flagged(self, tmp_path):
        root = make_pack(tmp_path,
                         skill_body="## Overview\nkey sk-abc123def456ghi78"
                                    "9jkl012mno\n\n"
                                    "## When to use this skill\nx\n\n"
                                    "## Instructions\nx\n\n## Output\nx\n")
        assert "E351" in codes(run_lint(load(root)))

    def test_allow_comment_on_next_line_suppresses(self, tmp_path):
        root = make_pack(tmp_path, knowledge=[
            ("example.md",
             "# example\ntoken: 'ZXhhbXBsZTEyMzQ1Njc4OTA='\n"
             "packforge: allow\n")])
        assert "E351" not in codes(run_lint(load(root)))

    def test_hex_digest_is_flagged(self, tmp_path):
        root = make_pack(tmp_path, knowledge=[
            ("hash.md", "# h\n" + "a" * 48 + "\n")])
        assert "E351" in codes(run_lint(load(root)))


class TestUniqueNames:
    def test_duplicate_skill_name_is_flagged_e360(self, tmp_path):
        root = make_pack(tmp_path)
        write_skill(root, "other-dir",
                    frontmatter={"name": "sample-skill",
                                 "description": "duplicate name",
                                 "license": "MIT"},
                    body="## Overview\nx\n\n## When to use this skill\nx\n"
                         "\n## Instructions\nx\n\n## Output\nx\n")
        assert "E360" in codes(run_lint(load(root)))

    def test_duplicate_manifest_entry_is_flagged_e361(self, tmp_path):
        root = make_pack(tmp_path)
        manifest_path = root / "manifest.yaml"
        manifest = yaml.safe_load(manifest_path.read_text(encoding="utf-8"))
        manifest["skills"].append({"name": "sample-skill",
                                    "version": "0.1.0"})
        manifest_path.write_text(yaml.safe_dump(manifest),
                                 encoding="utf-8")
        assert "E361" in codes(run_lint(load(root)))


class TestManifestResolution:
    def test_manifest_entry_without_skill_dir_is_flagged_e362(self, tmp_path):
        root = make_pack(tmp_path)
        manifest_path = root / "manifest.yaml"
        manifest = yaml.safe_load(manifest_path.read_text(encoding="utf-8"))
        manifest["skills"].append({"name": "nowhere-skill",
                                   "version": "0.1.0"})
        manifest_path.write_text(yaml.safe_dump(manifest),
                                 encoding="utf-8")
        assert "E362" in codes(run_lint(load(root)))

    def test_undeclared_skill_on_disk_warns_e363(self, tmp_path):
        root = make_pack(tmp_path)
        write_skill(root, "undeclared-skill")
        findings = run_lint(load(root))
        e363 = [f for f in findings if f.code == "E363"]
        assert e363 and e363[0].severity == WARN


class TestKnowledgeRouting:
    def test_missing_knowledge_file_is_flagged_e370(self, tmp_path):
        root = make_pack(tmp_path, route_knowledge=["knowledge/missing.md"])
        pack = load(root, strict_knowledge=False)
        assert "E370" in codes(run_lint(pack))

    def test_route_outside_knowledge_tree_is_flagged_e371(self, tmp_path):
        root = make_pack(tmp_path, knowledge=["shared.md"],
                         route_knowledge=["skills/sample-skill/README.md"])
        assert "E371" in codes(run_lint(load(root, strict_knowledge=False)))

    def test_valid_routing_is_clean(self, tmp_path):
        root = make_pack(tmp_path, knowledge=["shared.md"],
                         route_knowledge=["knowledge/shared.md"])
        assert run_lint(load(root)) == []


class TestFindingModel:
    def test_to_dict_shape_and_line_field(self):
        finding = Finding("E350", ERR, "skills/x/SKILL.md", "detail", 12)
        assert finding.to_dict() == {"code": "E350", "severity": "error",
                                     "file": "skills/x/SKILL.md",
                                     "detail": "detail", "line": 12}
        assert finding.is_error

    def test_to_dict_omits_missing_line(self):
        finding = Finding("E363", WARN, "manifest.yaml", "detail")
        assert "line" not in finding.to_dict()
        assert not finding.is_error
        assert not has_errors([finding])
        assert has_errors([finding, Finding("E1", ERR, "f", "d")])


class TestBundleLimitConstant:
    def test_default_guard_is_50_mb(self):
        assert BUNDLE_LIMIT_BYTES == 50 * 1024 * 1024
