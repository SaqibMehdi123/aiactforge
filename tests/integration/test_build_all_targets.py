"""Integration tests: build every target from the fixture pack and
re-parse each exported artifact (SDS Table 5, M4 row; FR-TEST-4).

Covers the full user path: library build_targets, the CLI build command
in both output modes with its exit codes, the FR-TEST-4 integration
round trip through the harness, and the export refusal for an invalid
pack.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from packforge.cli import main
from packforge.loader import load_pack
from packforge.platforms import build_targets
from packforge.testing import run_tests

FIXTURES = Path(__file__).resolve().parent.parent / "fixtures" / "packs"
MINI = FIXTURES / "mini"
BROKEN = FIXTURES / "broken"


@pytest.mark.integration
class TestBuildAllTargets:
    def test_all_targets_build_and_validate(self, tmp_path):
        pack = load_pack(MINI)
        outcome = build_targets(pack, "all", tmp_path)
        assert outcome.ok
        assert [r.target for r in outcome.results] == [
            "claude",
            "skills-sh",
            "clawhub",
            "cursor",
        ]
        for result in outcome.results:
            assert result.file_count > 0
            assert result.violations == ()

    def test_every_exported_skill_round_trips_strictly(self, tmp_path):
        pack = load_pack(MINI)
        build_targets(pack, "all", tmp_path)
        from packforge.loader import load_skill_dir
        from packforge.schema import validate_skill

        checked = 0
        for skill_md in sorted(tmp_path.rglob("SKILL.md")):
            skill = load_skill_dir(skill_md.parent)
            assert validate_skill(skill, strict=True) == []
            assert skill.name == skill_md.parent.name
            checked += 1
        # 4 targets x 2 skills (cursor copies the skill twice)
        assert checked >= 8

    def test_knowledge_routing_is_materialised_everywhere(self, tmp_path):
        pack = load_pack(MINI)
        build_targets(pack, "all", tmp_path)
        shared = list(tmp_path.rglob("shared.md"))
        assert len(shared) >= 4  # every target carries it in references/

    def test_build_is_reproducible_across_runs(self, tmp_path):
        pack = load_pack(MINI)
        first = tmp_path / "one"
        second = tmp_path / "two"
        build_targets(pack, "claude", first)
        build_targets(pack, "claude", second)
        zip_one = (first / "claude/zips/demo-a.zip").read_bytes()
        zip_two = (second / "claude/zips/demo-a.zip").read_bytes()
        assert zip_one == zip_two

    def test_invalid_pack_refuses_export(self):
        pack = load_pack(BROKEN)
        from packforge.errors import ExportError

        with pytest.raises(ExportError) as exc:
            build_targets(pack, "all", Path("/tmp/should-not-exist"))
        assert exc.value.code == "E500"


@pytest.mark.integration
class TestCliBuild:
    def test_build_all_exits_zero_text_mode(self, tmp_path, capsys):
        rc = main(
            [
                "build",
                "--pack-dir",
                str(MINI),
                "--target",
                "all",
                "--out",
                str(tmp_path),
            ]
        )
        out = capsys.readouterr().out
        assert rc == 0
        assert "claude" in out and "cursor" in out
        assert (tmp_path / "claude").is_dir()

    def test_build_single_target(self, tmp_path, capsys):
        rc = main(
            [
                "build",
                "--pack-dir",
                str(MINI),
                "--target",
                "clawhub",
                "--out",
                str(tmp_path),
            ]
        )
        assert rc == 0
        assert (tmp_path / "clawhub/PUBLISH.md").is_file()
        assert not (tmp_path / "claude").exists()

    def test_build_json_mode_contract(self, tmp_path, capsys):
        rc = main(
            [
                "build",
                "--pack-dir",
                str(MINI),
                "--target",
                "all",
                "--out",
                str(tmp_path),
                "--json",
            ]
        )
        payload = json.loads(capsys.readouterr().out)
        assert rc == 0
        assert payload["tool"] == "packforge"
        assert payload["target"] == "all"
        assert payload["summary"]["targets"] == 4
        assert {r["target"] for r in payload["results"]} == {
            "claude",
            "skills-sh",
            "clawhub",
            "cursor",
        }
        for result in payload["results"]:
            assert result["violations"] == []

    def test_build_invalid_pack_is_operational_exit_two(self, tmp_path, capsys):
        rc = main(
            [
                "build",
                "--pack-dir",
                str(BROKEN),
                "--target",
                "all",
                "--out",
                str(tmp_path),
                "--json",
            ]
        )
        payload = json.loads(capsys.readouterr().out)
        assert rc == 2
        assert payload["error"]["code"] == "E500"


@pytest.mark.integration
class TestIntegrationModeRoundTrip:
    """FR-TEST-4: the harness builds every target and re-parses them."""

    def test_integration_mode_runs_green_on_fixture(self, tmp_path):
        pack = load_pack(MINI)
        report = run_tests(pack, integration=True)
        integration = [r for r in report.results if r.check == "integration"]
        # 4 targets x 2 skills re-parsed and re-validated
        assert len(integration) >= 8
        assert all(r.status == "pass" for r in integration)
        assert report.passed

    def test_cli_test_integration_flag(self, tmp_path, capsys):
        rc = main(["test", "--pack-dir", str(MINI), "--integration"])
        out = capsys.readouterr().out
        assert rc == 0
        assert "integration" not in out or "passed" in out
