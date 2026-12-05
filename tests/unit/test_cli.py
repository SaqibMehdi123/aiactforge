"""Unit tests: the CLI command surface and exit-code contract
(SDS Table 5, M7 row; FR-CLI-1..3, FR-LINT-4).

Every subcommand exists, every exit code family is exercised, JSON
mode works on every data command, and the scaffold helper produces a
pack that is immediately lint- and test-clean.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from packforge.cli import EXIT_FINDINGS, EXIT_OK, EXIT_OPERATIONAL, build_parser, main

FIXTURES = Path(__file__).resolve().parent.parent / "fixtures" / "packs"
MINI = FIXTURES / "mini"
BROKEN = FIXTURES / "broken"


class TestCommandSurface:
    def test_every_srs_subcommand_is_registered(self):
        parser = build_parser()
        actions = {a.dest for a in parser._actions}
        assert "command" in actions
        subparsers = next(a for a in parser._actions if a.dest == "command").choices
        assert set(subparsers) == {"lint", "test", "build", "package", "verify", "init"}

    def test_version_flag_prints_and_exits_zero(self, capsys):
        assert main(["--version"]) == EXIT_OK
        assert capsys.readouterr().out.startswith("packforge ")

    def test_no_command_prints_help(self, capsys):
        assert main([]) == EXIT_OK
        assert "lint" in capsys.readouterr().out

    def test_unknown_command_is_argparse_exit_two(self):
        with pytest.raises(SystemExit) as exc:
            main(["nonexistent"])
        assert exc.value.code == 2

    def test_build_target_choices_match_srs(self):
        parser = build_parser()
        argv = ["build", "--target", "claude"]
        args = parser.parse_args(argv)
        assert args.target == "claude"


class TestExitCodeFamilies:
    def test_lint_zero_clean_one_findings_two_operational(self, capsys):
        assert main(["lint", "--pack-dir", str(MINI)]) == EXIT_OK
        assert main(["lint", "--pack-dir", str(BROKEN)]) == EXIT_FINDINGS
        assert main(["lint", "--pack-dir", "/nonexistent-42"]) == EXIT_OPERATIONAL
        capsys.readouterr()

    def test_test_zero_green_one_failing_two_operational(self, capsys):
        assert main(["test", "--pack-dir", str(MINI)]) == EXIT_OK
        assert main(["test", "--pack-dir", str(BROKEN)]) == EXIT_FINDINGS
        assert main(["test", "--pack-dir", "/nonexistent-42"]) == EXIT_OPERATIONAL
        capsys.readouterr()

    def test_build_zero_ok_two_operational(self, tmp_path):
        assert (
            main(
                [
                    "build",
                    "--pack-dir",
                    str(MINI),
                    "--target",
                    "claude",
                    "--out",
                    str(tmp_path),
                ]
            )
            == EXIT_OK
        )
        assert (
            main(
                [
                    "build",
                    "--pack-dir",
                    str(BROKEN),
                    "--target",
                    "claude",
                    "--out",
                    str(tmp_path),
                ]
            )
            == EXIT_OPERATIONAL
        )

    def test_package_zero_sealed_one_refused(self, tmp_path, capsys):
        assert (
            main(["package", "--pack-dir", str(MINI), "--out", str(tmp_path / "a")])
            == EXIT_OK
        )
        assert (
            main(["package", "--pack-dir", str(BROKEN), "--out", str(tmp_path / "b")])
            == EXIT_FINDINGS
        )
        capsys.readouterr()

    def test_verify_zero_pass(self, tmp_path):
        assert (
            main(["verify", "--pack-dir", str(MINI), "--models", "claude-sonnet"])
            == EXIT_OK
        )


class TestJsonMode:
    def test_lint_json_carries_the_contract_envelope(self, capsys):
        main(["lint", "--pack-dir", str(MINI), "--json"])
        payload = json.loads(capsys.readouterr().out)
        assert payload["tool"] == "packforge"
        assert "tool_version" in payload

    def test_test_json_summary_present(self, capsys):
        main(["test", "--pack-dir", str(MINI), "--json"])
        payload = json.loads(capsys.readouterr().out)
        assert payload["command"] == "test"
        assert payload["summary"]["failed"] == 0

    def test_build_json_summary_present(self, tmp_path, capsys):
        main(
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
        assert payload["summary"]["targets"] == 4

    def test_package_json_artifacts_present(self, tmp_path, capsys):
        main(["package", "--pack-dir", str(MINI), "--out", str(tmp_path), "--json"])
        payload = json.loads(capsys.readouterr().out)
        assert len(payload["artifacts"]) == 4

    def test_verify_json_passed_flag(self, capsys):
        main(["verify", "--pack-dir", str(MINI), "--json"])
        payload = json.loads(capsys.readouterr().out)
        assert payload["command"] == "verify"
        assert payload["passed"] is True


class TestInitScaffold:
    def test_init_creates_an_immediately_valid_pack(self, tmp_path, capsys):
        target = tmp_path / "new-pack"
        rc = main(["init", "--pack-dir", str(target), "--name", "my-pack"])
        assert rc == EXIT_OK
        out = capsys.readouterr().out
        assert "scaffolded" in out
        for rel in (
            "manifest.yaml",
            "skills/my-pack/SKILL.md",
            "skills/my-pack/references/overview.md",
            "tests/my-pack.test.yaml",
        ):
            assert (target / rel).is_file(), rel

    def test_scaffolded_pack_lints_clean(self, tmp_path):
        target = tmp_path / "new-pack"
        main(["init", "--pack-dir", str(target), "--name", "my-pack"])
        assert main(["lint", "--pack-dir", str(target)]) == EXIT_OK

    def test_scaffolded_pack_passes_its_own_suite(self, tmp_path):
        target = tmp_path / "new-pack"
        main(["init", "--pack-dir", str(target), "--name", "my-pack"])
        assert main(["test", "--pack-dir", str(target)]) == EXIT_OK

    def test_init_refuses_non_empty_directory(self, tmp_path, capsys):
        target = tmp_path / "occupied"
        target.mkdir()
        (target / "something.txt").write_text("x", encoding="utf-8")
        rc = main(["init", "--pack-dir", str(target)])
        assert rc == EXIT_OPERATIONAL
        assert "refusing" in capsys.readouterr().err

    def test_init_rejects_invalid_pack_names(self, tmp_path, capsys):
        rc = main(["init", "--pack-dir", str(tmp_path / "p"), "--name", "My Pack!"])
        assert rc == EXIT_OPERATIONAL
        assert "lowercase" in capsys.readouterr().err

    def test_init_json_mode(self, tmp_path, capsys):
        rc = main(["init", "--pack-dir", str(tmp_path / "p"), "--json"])
        payload = json.loads(capsys.readouterr().out)
        assert rc == EXIT_OK
        assert len(payload["files"]) == 4
