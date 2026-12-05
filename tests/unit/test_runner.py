"""Unit tests for the test harness runner (SDS Table 5, M3 row).

Grammar enforcement (closed set, loud failures), the three check types
with both polarities, harness error codes E4xx, and the report contract.
"""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml
from packutil import make_pack, write_skill

from packforge.errors import HarnessError
from packforge.loader import load_pack
from packforge.testing import (
    CheckResult,
    TestReport,
    parse_test_file,
    run_tests,
)

SLOW_SCRIPT = ("slow.sh", "#!/bin/sh\nsleep 2\n")
TIER_SCRIPT = ("check.py", "import sys\nprint('TIER:', 'high-risk')\nsys.exit(0)\n")


def _write_test(pack_root: Path, skill: str, checks: list) -> Path:
    test_dir = pack_root / "tests"
    test_dir.mkdir(exist_ok=True)
    path = test_dir / f"{skill}.test.yaml"
    path.write_text(
        yaml.safe_dump({"skill": skill, "checks": checks}), encoding="utf-8"
    )
    return path


class TestGrammar:
    def test_valid_file_parses_into_spec(self, tmp_path):
        root = make_pack(tmp_path)
        path = _write_test(
            root,
            "sample-skill",
            [
                {"type": "body-sections", "required": ["Overview", "Instructions"]},
                {"type": "file-exists", "path": "references/note.md"},
            ],
        )
        spec = parse_test_file(path)
        assert spec.skill == "sample-skill"
        assert len(spec.checks) == 2

    def test_unknown_check_type_fails_loudly_e400(self, tmp_path):
        root = make_pack(tmp_path)
        path = _write_test(
            root, "sample-skill", [{"type": "llm-judge", "prompt": "hello"}]
        )
        with pytest.raises(HarnessError) as exc:
            parse_test_file(path)
        assert exc.value.code == "E400"
        assert "closed" in exc.value.detail

    def test_unknown_key_for_known_type_fails_e403(self, tmp_path):
        root = make_pack(tmp_path)
        path = _write_test(
            root, "sample-skill", [{"type": "file-exists", "path": "x", "mode": "soft"}]
        )
        with pytest.raises(HarnessError) as exc:
            parse_test_file(path)
        assert exc.value.code == "E403"
        assert "mode" in exc.value.detail

    def test_missing_skill_field_fails_e403(self, tmp_path):
        root = make_pack(tmp_path)
        path = root / "tests" / "sample-skill.test.yaml"
        path.parent.mkdir(exist_ok=True)
        path.write_text("checks:\n  - type: file-exists\n    path: x\n")
        with pytest.raises(HarnessError) as exc:
            parse_test_file(path)
        assert exc.value.code == "E403"

    def test_malformed_yaml_fails_e403(self, tmp_path):
        root = make_pack(tmp_path)
        path = root / "tests" / "sample-skill.test.yaml"
        path.parent.mkdir(exist_ok=True)
        path.write_text("skill: [unclosed\n")
        with pytest.raises(HarnessError) as exc:
            parse_test_file(path)
        assert exc.value.code == "E403"

    def test_body_sections_without_required_fails_e404(self, tmp_path):
        root = make_pack(tmp_path)
        path = _write_test(
            root, "sample-skill", [{"type": "body-sections", "required": []}]
        )
        with pytest.raises(HarnessError) as exc:
            parse_test_file(path)
        assert exc.value.code == "E404"

    def test_script_run_without_any_expectation_fails_e404(self, tmp_path):
        root = make_pack(tmp_path)
        path = _write_test(
            root, "sample-skill", [{"type": "script-run", "script": "scripts/x.sh"}]
        )
        with pytest.raises(HarnessError) as exc:
            parse_test_file(path)
        assert exc.value.code == "E404"

    def test_file_exists_without_path_fails_e404(self, tmp_path):
        root = make_pack(tmp_path)
        path = _write_test(root, "sample-skill", [{"type": "file-exists"}])
        with pytest.raises(HarnessError) as exc:
            parse_test_file(path)
        assert exc.value.code == "E404"


class TestRunTests:
    def test_missing_test_file_fails_the_skill_e402(self, tmp_path):
        root = make_pack(tmp_path)
        report = run_tests(load_pack(root))
        assert not report.passed
        fail = next(r for r in report.results if r.code == "E402")
        assert fail.skill == "sample-skill"
        assert "FR-TEST-1" in fail.detail

    def test_skill_name_mismatch_fails_e401(self, tmp_path):
        root = make_pack(tmp_path)
        # file serves skill sample-skill but declares another skill
        path = root / "tests" / "sample-skill.test.yaml"
        path.parent.mkdir(exist_ok=True)
        path.write_text(
            yaml.safe_dump(
                {
                    "skill": "other-skill",
                    "checks": [{"type": "file-exists", "path": "SKILL.md"}],
                }
            ),
            encoding="utf-8",
        )
        report = run_tests(load_pack(root))
        fails = [r for r in report.results if r.status == "fail"]
        assert any(r.code == "E401" for r in fails)

    def test_grammar_error_fails_only_that_skill(self, tmp_path):
        root = make_pack(tmp_path)
        _write_test(root, "sample-skill", [{"type": "bogus"}])
        report = run_tests(load_pack(root))
        fail = next(r for r in report.results if r.status == "fail")
        assert fail.code == "E400"

    def test_clean_suite_passes(self, tmp_path):
        root = make_pack(tmp_path)
        write_skill(root, "sample-skill", references=[("note.md", "n\n")])
        _write_test(
            root,
            "sample-skill",
            [
                {
                    "type": "body-sections",
                    "required": ["Overview", "Instructions", "Output"],
                },
                {"type": "file-exists", "path": "references/note.md"},
            ],
        )
        report = run_tests(load_pack(root))
        assert report.passed
        assert report.summary == {"passed": 2, "failed": 0, "skipped": 0}

    def test_body_sections_failure_reports_missing_names(self, tmp_path):
        root = make_pack(tmp_path, skill_body="## Overview\nonly overview\n")
        _write_test(
            root,
            "sample-skill",
            [{"type": "body-sections", "required": ["Overview", "Instructions"]}],
        )
        report = run_tests(load_pack(root))
        fail = report.results[0]
        assert fail.status == "fail"
        assert "Instructions" in fail.detail

    def test_file_exists_failure_and_traversal(self, tmp_path):
        root = make_pack(tmp_path)
        write_skill(root, "sample-skill", references=[("note.md", "n\n")])
        _write_test(
            root,
            "sample-skill",
            [
                {"type": "file-exists", "path": "references/ghost.md"},
                {"type": "file-exists", "path": "../../etc/passwd"},
            ],
        )
        report = run_tests(load_pack(root))
        codes = {r.code for r in report.results if r.status == "fail"}
        assert None in codes  # plain missing-file failure
        assert "E405" in codes  # traversal attempt

    def test_script_run_with_expectations_both_polarities(self, tmp_path):
        root = make_pack(tmp_path)
        write_skill(root, "sample-skill", scripts=[TIER_SCRIPT])
        _write_test(
            root,
            "sample-skill",
            [
                {
                    "type": "script-run",
                    "script": "scripts/check.py",
                    "expect_exit": 0,
                    "expect_stdout_contains": "TIER: high-risk",
                },
                {"type": "script-run", "script": "scripts/check.py", "expect_exit": 1},
                {
                    "type": "script-run",
                    "script": "scripts/check.py",
                    "expect_stdout_contains": "no-such-token",
                },
            ],
        )
        report = run_tests(load_pack(root))
        statuses = [r.status for r in report.results]
        assert statuses[0] == "pass"
        assert statuses[1] == "fail" and statuses[2] == "fail"
        assert "exit code 0" in report.results[1].detail
        assert "missing" in report.results[2].detail

    def test_stderr_not_contains_expectation(self, tmp_path):
        root = make_pack(tmp_path)
        write_skill(
            root,
            "sample-skill",
            scripts=[("warn.sh", "#!/bin/sh\necho done; echo warn >&2; exit 0\n")],
        )
        _write_test(
            root,
            "sample-skill",
            [
                {
                    "type": "script-run",
                    "script": "scripts/warn.sh",
                    "expect_exit": 0,
                    "expect_stderr_not_contains": "Traceback",
                }
            ],
        )
        report = run_tests(load_pack(root))
        assert report.passed

    def test_stderr_not_contains_fails_when_present(self, tmp_path):
        root = make_pack(tmp_path)
        write_skill(
            root,
            "sample-skill",
            scripts=[("warn.sh", "#!/bin/sh\necho Traceback-ish >&2; exit 0\n")],
        )
        _write_test(
            root,
            "sample-skill",
            [
                {
                    "type": "script-run",
                    "script": "scripts/warn.sh",
                    "expect_exit": 0,
                    "expect_stderr_not_contains": "Traceback-ish",
                }
            ],
        )
        report = run_tests(load_pack(root))
        assert not report.passed
        assert "stderr unexpectedly contains" in report.results[0].detail

    def test_timeout_surfaces_as_e406(self, tmp_path):
        root = make_pack(tmp_path)
        write_skill(root, "sample-skill", scripts=[SLOW_SCRIPT])
        _write_test(
            root,
            "sample-skill",
            [
                {
                    "type": "script-run",
                    "script": "scripts/slow.sh",
                    "expect_exit": 0,
                    "timeout_s": 1,
                }
            ],
        )
        report = run_tests(load_pack(root))
        fail = report.results[0]
        assert fail.status == "fail" and fail.code == "E406"

    def test_dependency_order_runs_file_exists_before_script_run(self, tmp_path):
        root = make_pack(tmp_path)
        write_skill(root, "sample-skill", scripts=[TIER_SCRIPT])
        _write_test(
            root,
            "sample-skill",
            [
                {"type": "script-run", "script": "scripts/check.py", "expect_exit": 0},
                {"type": "file-exists", "path": "SKILL.md"},
            ],
        )
        report = run_tests(load_pack(root))
        kinds = [r.check for r in report.results]
        assert kinds.index("file-exists") < kinds.index("script-run")


class TestReportContract:
    def test_passed_and_summary(self):
        ok = CheckResult("a", "body-sections", "pass", "ok")
        ko = CheckResult("a", "file-exists", "fail", "missing")
        report = TestReport((ok, ko))
        assert not report.passed
        assert report.summary == {"passed": 1, "failed": 1, "skipped": 0}

    def test_to_json_contract_shape(self):
        ok = CheckResult(
            "a", "script-run", "pass", "ok", duration_ms=12, extra=(("exit_code", 0),)
        )
        report = TestReport((ok,))
        payload = report.to_json()
        assert payload["summary"] == {"passed": 1, "failed": 0, "skipped": 0}
        result = payload["results"][0]
        assert result["skill"] == "a"
        assert result["check"] == "script-run"
        assert result["status"] == "pass"
        assert result["duration_ms"] == 12
        assert result["exit_code"] == 0

    def test_to_text_has_per_skill_totals(self):
        ok = CheckResult("alpha", "body-sections", "pass", "ok")
        ko = CheckResult("alpha", "file-exists", "fail", "missing", code="E405")
        ok2 = CheckResult("beta", "body-sections", "pass", "ok")
        text = TestReport((ok, ko, ok2)).to_text()
        assert "alpha: 1/2 passed [FAIL]" in text
        assert "beta: 1/1 passed [ok]" in text
        assert "1 failed" in text

    def test_skipped_counts_are_reported(self):
        skip = CheckResult("a", "integration", "skipped", "exporters n/a")
        report = TestReport((skip,))
        assert report.passed
        assert report.summary["skipped"] == 1
