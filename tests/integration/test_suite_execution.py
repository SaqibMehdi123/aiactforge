# -*- coding: utf-8 -*-
"""Integration tests: the fixture skills' own test files execute green
through the real harness and CLI (SDS Table 5, M3 row).

The mini fixture pack now ships real test files for both skills, so the
full path — parse grammar, run checks, sandbox scripts, aggregate the
report, drive the CLI exit codes — runs exactly as a user would.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from packforge.cli import main
from packforge.loader import load_pack
from packforge.testing import run_tests

FIXTURES = Path(__file__).resolve().parent.parent / "fixtures" / "packs"
MINI = FIXTURES / "mini"
BROKEN = FIXTURES / "broken"


@pytest.mark.integration
class TestFixtureSuites:
    def test_mini_pack_suites_all_pass(self):
        report = run_tests(load_pack(MINI))
        assert report.passed
        assert report.summary == {"passed": 4, "failed": 0, "skipped": 0}

    def test_demo_b_script_runs_inside_sandbox(self):
        report = run_tests(load_pack(MINI))
        script_results = [r for r in report.results
                          if r.check == "script-run"]
        assert len(script_results) == 1
        result = script_results[0]
        assert result.status == "pass"
        assert result.to_dict()["exit_code"] == 0
        assert result.duration_ms >= 0

    def test_broken_pack_fails_for_missing_test_files(self):
        report = run_tests(load_pack(BROKEN))
        assert not report.passed
        missing = [r for r in report.results if r.code == "E402"]
        assert {r.skill for r in missing} == {"Bad_A", "bad-b"}


@pytest.mark.integration
class TestCliTestCommand:
    def test_green_suite_exits_zero_text_mode(self, capsys):
        rc = main(["test", "--pack-dir", str(MINI)])
        out = capsys.readouterr().out
        assert rc == 0
        assert "4 passed" in out
        assert "demo-b" in out

    def test_green_suite_json_mode_contract(self, capsys):
        rc = main(["test", "--pack-dir", str(MINI), "--json"])
        payload = json.loads(capsys.readouterr().out)
        assert rc == 0
        assert payload["tool"] == "packforge"
        assert payload["command"] == "test"
        assert payload["summary"] == {"passed": 4, "failed": 0,
                                      "skipped": 0}
        skills = {r["skill"] for r in payload["results"]}
        assert skills == {"demo-a", "demo-b"}

    def test_failing_suite_exits_one(self, capsys):
        rc = main(["test", "--pack-dir", str(BROKEN)])
        out = capsys.readouterr().out
        assert rc == 1
        assert "E402" in out

    def test_operational_failure_exits_two(self, tmp_path, capsys):
        rc = main(["test", "--pack-dir", str(tmp_path)])
        assert rc == 2
        assert "E103" in capsys.readouterr().err
