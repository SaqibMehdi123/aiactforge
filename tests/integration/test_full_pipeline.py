"""Integration tests: the full pipeline — lint, test, build, package,
verify — in one run against the real fixture pack (SDS Table 5, M5 row).

This is the production path a release runs: every gate, every artifact
and every CLI exit code, exactly as CI would drive it.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from packforge.cli import main
from packforge.loader import load_pack
from packforge.packaging import package
from packforge.verify import verify_pack

FIXTURES = Path(__file__).resolve().parent.parent / "fixtures" / "packs"
MINI = FIXTURES / "mini"


@pytest.mark.integration
class TestFullPipeline:
    def test_lint_test_build_package_verify_in_one_run(self, tmp_path):
        # 1. lint gate
        rc = main(["lint", "--pack-dir", str(MINI)])
        assert rc == 0

        # 2. suites
        rc = main(["test", "--pack-dir", str(MINI)])
        assert rc == 0

        # 3. build all targets
        rc = main(
            [
                "build",
                "--pack-dir",
                str(MINI),
                "--target",
                "all",
                "--out",
                str(tmp_path / "dist"),
            ]
        )
        assert rc == 0
        for target in ("claude", "skills-sh", "clawhub", "cursor"):
            assert (tmp_path / "dist" / target).is_dir()

        # 4. package seals dist
        outcome = package(MINI, tmp_path / "sealed")
        assert not outcome.blocked
        assert len(outcome.artifacts) == 4
        for name in (
            "claude.zip",
            "skills-sh.zip",
            "clawhub.zip",
            "cursor.zip",
            "SHA256SUMS",
            "manifest.json",
            "CHANGELOG.md",
        ):
            assert (tmp_path / "sealed" / name).is_file(), name

        # 5. verify updates the matrix inside the sealed dist
        pack = load_pack(MINI)
        evidence = verify_pack(
            pack,
            ["claude-sonnet"],
            evidence_path=tmp_path / "sealed" / "verify-evidence.json",
        )
        assert evidence.passed
        manifest = json.loads(
            (tmp_path / "sealed" / "manifest.json").read_text(encoding="utf-8")
        )
        assert manifest["compatibility"] == {"claude-sonnet": "pass"}

    def test_sealed_zips_round_trip_through_the_loader(self, tmp_path):
        package(MINI, tmp_path / "dist")
        import zipfile

        skills = 0
        for target in ("claude", "skills-sh", "clawhub", "cursor"):
            with zipfile.ZipFile(tmp_path / "dist" / f"{target}.zip") as zf:
                for name in zf.namelist():
                    if name.endswith("SKILL.md"):
                        skill_dir = name.rsplit("/", 1)[0]
                        with zf.open(skill_dir + "/SKILL.md") as handle:
                            text = handle.read().decode("utf-8")
                        skills += 1
                        from packforge.loader import split_frontmatter

                        frontmatter, _ = split_frontmatter(text)
                        assert frontmatter["name"] == skill_dir.rsplit("/", 1)[-1]
        assert skills >= 8  # four targets x two skills

    def test_package_refuses_the_broken_pack(self, tmp_path):
        outcome = package(FIXTURES / "broken", tmp_path / "dist")
        assert outcome.blocked
        assert outcome.reasons
        assert not (tmp_path / "dist" / "claude.zip").exists()


@pytest.mark.integration
class TestCliPackageAndVerify:
    def test_package_json_mode_contract(self, tmp_path, capsys):
        rc = main(
            ["package", "--pack-dir", str(MINI), "--out", str(tmp_path), "--json"]
        )
        payload = json.loads(capsys.readouterr().out)
        assert rc == 0
        assert payload["summary"]["skills"] == 2
        assert payload["summary"]["artifacts"] == 4
        assert {a["file"] for a in payload["artifacts"]} == {
            "claude.zip",
            "skills-sh.zip",
            "clawhub.zip",
            "cursor.zip",
        }
        for artifact in payload["artifacts"]:
            assert len(artifact["sha256"]) == 64

    def test_package_refusal_exits_one_with_reasons(self, tmp_path, capsys):
        rc = main(
            [
                "package",
                "--pack-dir",
                str(FIXTURES / "broken"),
                "--out",
                str(tmp_path / "dist"),
            ]
        )
        out = capsys.readouterr().out
        assert rc == 1
        assert "refusing" in out

    def test_verify_json_mode_contract(self, tmp_path, capsys):
        rc = main(
            [
                "verify",
                "--pack-dir",
                str(MINI),
                "--models",
                "claude-sonnet,gpt-5",
                "--json",
            ]
        )
        payload = json.loads(capsys.readouterr().out)
        assert rc == 0
        assert payload["passed"] is True
        assert set(payload["models"]) == {"claude-sonnet", "gpt-5"}
        assert payload["suite"]["failed"] == 0
        # default evidence path: dist/ next to the pack
        assert payload["evidence"].endswith("verify-evidence.json")

    def test_verify_text_mode_reports_matrix(self, tmp_path, capsys):
        rc = main(["verify", "--pack-dir", str(MINI), "--models", "claude-sonnet"])
        out = capsys.readouterr().out
        assert rc == 0
        assert "claude-sonnet" in out
        assert "verified" in out
