# -*- coding: utf-8 -*-
"""Integration tests: the broken fixture produces the exact expected
finding set, and the CLI exit-code contract holds (SDS Table 5, M2).

Runs the real fixture packs on disk through both the library API and
the command line surface with all three exit codes exercised.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from packforge.cli import main
from packforge.loader import load_pack
from packforge.lint import run_lint

FIXTURES = Path(__file__).resolve().parent.parent / "fixtures" / "packs"
MINI = FIXTURES / "mini"
BROKEN = FIXTURES / "broken"


@pytest.mark.integration
class TestBrokenPackFindings:
    """The deliberately broken fixture yields the expected finding set."""

    def test_expected_code_set_is_reported(self):
        pack = load_pack(BROKEN, strict_knowledge=False)
        found = {f.code for f in run_lint(pack)}
        # schema findings keep their E2xx codes in the lint pass
        assert {"E201", "E203", "E204", "E208"} <= found
        assert {"E205", "E206", "E207"} <= found
        # body shape findings
        assert "E310" in found
        # pack-level invariants: name/dir mismatch breaks resolution
        assert {"E362", "E363"} <= found

    def test_every_finding_carries_file_and_severity(self):
        pack = load_pack(BROKEN, strict_knowledge=False)
        for finding in run_lint(pack):
            assert finding.file
            assert finding.severity in ("error", "warning")
            assert finding.detail

    def test_mini_fixture_is_clean(self):
        pack = load_pack(MINI)
        assert run_lint(pack) == []


@pytest.mark.integration
class TestCliLintExitCodes:
    """FR-LINT-4: 0 clean, 1 findings, 2 operational, in both modes."""

    def test_clean_pack_exits_zero(self, capsys):
        rc = main(["lint", "--pack-dir", str(MINI)])
        assert rc == 0
        assert "0 errors" in capsys.readouterr().out

    def test_findings_exit_one_text_mode(self, capsys):
        rc = main(["lint", "--pack-dir", str(BROKEN)])
        out = capsys.readouterr().out
        assert rc == 1
        assert "E310" in out

    def test_findings_exit_one_json_mode(self, capsys):
        rc = main(["lint", "--pack-dir", str(BROKEN), "--json"])
        payload = json.loads(capsys.readouterr().out)
        assert rc == 1
        assert payload["tool"] == "packforge"
        assert payload["command"] == "lint"
        assert payload["summary"]["errors"] > 0
        codes = {f["code"] for f in payload["findings"]}
        assert {"E203", "E310"} <= codes
        for finding in payload["findings"]:
            assert {"code", "severity", "file", "detail"} <= set(finding)

    def test_json_mode_on_clean_pack_has_empty_findings(self, capsys):
        rc = main(["lint", "--pack-dir", str(MINI), "--json"])
        payload = json.loads(capsys.readouterr().out)
        assert rc == 0
        assert payload["findings"] == []
        assert payload["summary"]["skills"] == 2

    def test_missing_manifest_is_operational_exit_two(self, tmp_path,
                                                      capsys):
        rc = main(["lint", "--pack-dir", str(tmp_path), "--json"])
        payload = json.loads(capsys.readouterr().out)
        assert rc == 2
        assert payload["error"]["code"] == "E103"

    def test_no_strict_flag_drops_e208(self, capsys):
        rc = main(["lint", "--pack-dir", str(BROKEN), "--no-strict"])
        out = capsys.readouterr().out
        assert rc == 1
        assert "E208" not in out
        assert "E203" in out

    def test_version_flag(self, capsys):
        rc = main(["--version"])
        assert rc == 0
        assert capsys.readouterr().out.startswith("packforge ")

    def test_no_command_prints_help(self, capsys):
        rc = main([])
        assert rc == 0
        assert "lint" in capsys.readouterr().out
