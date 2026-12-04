# -*- coding: utf-8 -*-
"""Unit tests for packaging and verify (SDS Table 5, M5 row).

Gates (refuse on lint/test/semver failures), sealed artifacts, SHA-256
checksums, manifest.json fields, changelog entries, reproducibility
(two builds, identical digests) and the model-compatibility matrix.
"""
from __future__ import annotations

import json
from pathlib import Path

from packforge.loader import load_pack
from packforge.packaging import SEMVER_RE, package
from packforge.verify import verify_pack

from packutil import make_pack, write_skill

CANONICAL_BODY = ("## Overview\nx\n\n## When to use this skill\nx\n\n"
                  "## Instructions\nx\n\n## Output\nx\n")
TESTS = {"skill": "sample-skill",
         "checks": [{"type": "body-sections",
                     "required": ["Overview", "Instructions", "Output"]}]}


def _full_pack(root: Path) -> Path:
    """A complete, green pack: skill + knowledge + test file."""
    pack_root = make_pack(root, knowledge=["shared.md"],
                          route_knowledge=["knowledge/shared.md"])
    tests = pack_root / "tests"
    tests.mkdir(exist_ok=True)
    (tests / "sample-skill.test.yaml").write_text(
        json.dumps(TESTS, indent=2), encoding="utf-8")
    return pack_root


class TestSemver:
    def test_valid_versions_match(self):
        for version in ("0.1.0", "1.2.3", "10.20.30", "1.0.0-alpha.1",
                        "2.0.0-rc.1+build.5"):
            assert SEMVER_RE.match(version), version

    def test_invalid_versions_are_rejected(self):
        for version in ("1.2", "v1.2.3", "1.2.3.4", "01.2.3", "latest",
                        "", "1.2.x"):
            assert not SEMVER_RE.match(version), version


class TestPackageGates:
    def test_green_pack_is_packaged(self, tmp_path):
        root = _full_pack(tmp_path / "pack")
        outcome = package(root, tmp_path / "dist")
        assert not outcome.blocked
        assert outcome.reasons == ()
        assert len(outcome.artifacts) == 4

    def test_lint_failure_refuses_without_writing(self, tmp_path):
        root = _full_pack(tmp_path / "pack")
        (root / "skills" / "sample-skill" / "SKILL.md").write_text(
            "---\nname: sample-skill\n---\n## Overview\nx\n",
            encoding="utf-8")
        outcome = package(root, tmp_path / "dist")
        assert outcome.blocked
        codes = {f.code for f in outcome.reasons}
        assert "E201" in codes  # missing description flows through
        assert not (tmp_path / "dist").exists() or \
            not any((tmp_path / "dist").iterdir())

    def test_test_failure_refuses(self, tmp_path):
        root = _full_pack(tmp_path / "pack")
        # lint stays green; only the suite fails (missing referenced file)
        (root / "tests" / "sample-skill.test.yaml").write_text(
            json.dumps({"skill": "sample-skill",
                        "checks": [{"type": "file-exists",
                                    "path": "references/ghost.md"}]}),
            encoding="utf-8")
        outcome = package(root, tmp_path / "dist")
        assert outcome.blocked
        assert any("ghost.md" in f.detail for f in outcome.reasons)

    def test_skip_tests_bypasses_the_test_gate_only(self, tmp_path):
        root = _full_pack(tmp_path / "pack")
        (root / "tests" / "sample-skill.test.yaml").write_text(
            json.dumps({"skill": "sample-skill",
                        "checks": [{"type": "file-exists",
                                    "path": "references/ghost.md"}]}),
            encoding="utf-8")
        outcome = package(root, tmp_path / "dist", skip_tests=True)
        assert not outcome.blocked  # lint still green; tests skipped

    def test_bad_semver_refuses_e602(self, tmp_path):
        import yaml
        root = _full_pack(tmp_path / "pack")
        manifest = yaml.safe_load((root / "manifest.yaml").read_text())
        manifest["version"] = "1.2"
        (root / "manifest.yaml").write_text(yaml.safe_dump(manifest))
        outcome = package(root, tmp_path / "dist")
        assert outcome.blocked
        assert any(f.code == "E602" for f in outcome.reasons)

    def test_bad_skill_semver_refuses_e602(self, tmp_path):
        import yaml
        root = _full_pack(tmp_path / "pack")
        manifest = yaml.safe_load((root / "manifest.yaml").read_text())
        manifest["skills"][0]["version"] = "latest"
        (root / "manifest.yaml").write_text(yaml.safe_dump(manifest))
        outcome = package(root, tmp_path / "dist")
        assert any(f.code == "E602" for f in outcome.reasons)


class TestSealedArtifacts:
    def test_per_platform_zips_and_checksums(self, tmp_path):
        root = _full_pack(tmp_path / "pack")
        dist = tmp_path / "dist"
        outcome = package(root, dist)
        for target in ("claude", "skills-sh", "clawhub", "cursor"):
            assert (dist / f"{target}.zip").is_file()
        sums = (dist / "SHA256SUMS").read_text(encoding="utf-8")
        assert sums.count("\n") == 4
        for line in sums.strip().splitlines():
            digest, name = line.split("  ")
            assert len(digest) == 64 and (dist / name).is_file()
        for artifact in outcome.artifacts:
            assert set(artifact) == {"file", "sha256", "bytes"}

    def test_manifest_json_fields(self, tmp_path):
        root = _full_pack(tmp_path / "pack")
        dist = tmp_path / "dist"
        package(root, dist)
        payload = json.loads((dist / "manifest.json").read_text())
        assert payload["pack"] == "sample"
        assert payload["pack_version"] == "0.1.0"
        assert payload["skills"] == [{"name": "sample-skill",
                                      "version": "0.1.0"}]
        assert payload["targets"] == ["claude", "skills-sh", "clawhub",
                                      "cursor"]
        assert payload["licenses"]["clawhub"] == "MIT-0"
        assert payload["test_summary"]["failed"] == 0
        assert "generated_at" in payload
        assert len(payload["artifacts"]) == 4

    def test_changelog_entry_is_written(self, tmp_path):
        root = _full_pack(tmp_path / "pack")
        dist = tmp_path / "dist"
        package(root, dist)
        text = (dist / "CHANGELOG.md").read_text(encoding="utf-8")
        assert "## 0.1.0 —" in text
        assert "Release 0.1.0 of sample." in text

    def test_changelog_appends_new_version_on_rerun(self, tmp_path):
        root = _full_pack(tmp_path / "pack")
        dist = tmp_path / "dist"
        package(root, dist)
        import yaml
        manifest = yaml.safe_load((root / "manifest.yaml").read_text())
        manifest["version"] = "0.2.0"
        (root / "manifest.yaml").write_text(yaml.safe_dump(manifest))
        package(root, dist)
        text = (dist / "CHANGELOG.md").read_text(encoding="utf-8")
        assert text.index("## 0.2.0") < text.index("## 0.1.0")

    def test_build_is_reproducible(self, tmp_path):
        """FR-PACK-2 / NFR-4: identical inputs, identical digests."""
        root_one = _full_pack(tmp_path / "one")
        root_two = _full_pack(tmp_path / "two")
        dist_one, dist_two = tmp_path / "d1", tmp_path / "d2"
        first = package(root_one, dist_one)
        second = package(root_two, dist_two)
        assert [a["sha256"] for a in first.artifacts] == \
            [a["sha256"] for a in second.artifacts]
        assert (dist_one / "SHA256SUMS").read_bytes() == \
            (dist_two / "SHA256SUMS").read_bytes()
        for target in ("claude", "skills-sh", "clawhub", "cursor"):
            assert (dist_one / f"{target}.zip").read_bytes() == \
                (dist_two / f"{target}.zip").read_bytes()


class TestVerify:
    def test_verify_runs_suites_and_records_matrix(self, tmp_path):
        root = _full_pack(tmp_path / "pack")
        pack = load_pack(root)
        evidence = verify_pack(pack, ["claude-sonnet", "gpt-5"],
                              evidence_path=tmp_path / "evidence.json")
        assert evidence.passed
        assert evidence.models["claude-sonnet"]["status"] == "pass"
        assert evidence.models["gpt-5"]["suite"]["passed"] == 1
        payload = json.loads((tmp_path / "evidence.json").read_text())
        assert payload["passed"] is True
        assert set(payload["models"]) == {"claude-sonnet", "gpt-5"}

    def test_verify_defaults_to_manifest_models(self, tmp_path):
        root = _full_pack(tmp_path / "pack")
        import yaml
        manifest = yaml.safe_load((root / "manifest.yaml").read_text())
        manifest["models"] = ["claude-sonnet"]
        (root / "manifest.yaml").write_text(yaml.safe_dump(manifest))
        pack = load_pack(root)
        evidence = verify_pack(pack)
        assert set(evidence.models) == {"claude-sonnet"}
        assert (root.parent / "dist" / "verify-evidence.json").is_file()

    def test_failing_suite_fails_verification(self, tmp_path):
        root = _full_pack(tmp_path / "pack")
        (root / "tests" / "sample-skill.test.yaml").write_text(
            json.dumps({"skill": "sample-skill",
                        "checks": [{"type": "file-exists",
                                    "path": "references/ghost.md"}]}),
            encoding="utf-8")
        pack = load_pack(root)
        evidence = verify_pack(pack, ["m"],
                               evidence_path=tmp_path / "e.json")
        assert not evidence.passed
        assert evidence.models["m"]["status"] == "fail"

    def test_verify_updates_dist_manifest_matrix(self, tmp_path):
        root = _full_pack(tmp_path / "pack")
        dist = tmp_path / "dist"
        package(root, dist)
        payload_before = json.loads(
            (dist / "manifest.json").read_text())
        assert payload_before["compatibility"] == {}
        pack = load_pack(root)
        evidence = verify_pack(pack, ["claude-sonnet"],
                               evidence_path=dist / "verify-evidence.json")
        payload_after = json.loads((dist / "manifest.json").read_text())
        assert payload_after["compatibility"] == {"claude-sonnet": "pass"}
        assert evidence.passed

    def test_to_text_renders_matrix_and_verdict(self, tmp_path):
        root = _full_pack(tmp_path / "pack")
        pack = load_pack(root)
        evidence = verify_pack(pack, ["model-a"],
                               evidence_path=tmp_path / "e.json")
        text = evidence.to_text()
        assert "model-a" in text
        assert "verified" in text
        assert "evidence" in text
