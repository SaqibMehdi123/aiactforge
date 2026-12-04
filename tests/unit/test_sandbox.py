# -*- coding: utf-8 -*-
"""Unit tests for the script sandbox (SDS Table 5, M3 row).

Timeout enforcement, HOME isolation, environment whitelisting, stream
capture and the network policy are each asserted with a real child
process; the unshare branches are pinned with monkeypatched detection.
"""
from __future__ import annotations

import os
from pathlib import Path

import pytest

from packforge import sandbox
from packforge.errors import HarnessError
from packforge.sandbox import (
    SandboxPolicy, detect_unshare, run_script,
)

SLOW = ("slow.sh", "#!/bin/sh\nsleep 2\n")
ECHOER = ("echo.sh", "#!/bin/sh\necho out-line\necho err-line >&2\n"
                     "exit 3\n")
PROBER = ("probe.sh", "#!/bin/sh\necho HOME=$HOME\n"
                      "echo SENTINEL=${SENTINEL:-missing}\n"
                      "exit 0\n")
BIGPRINT = ("bigprint.sh", "#!/bin/sh\ni=0\n"
                            "while [ $i -lt 40 ]; do\n"
                            "  echo 012345678901234567890123456789012345\n"
                            "  i=$((i+1))\ndone\n")


@pytest.fixture()
def skill_root(tmp_path: Path) -> Path:
    (tmp_path / "scripts").mkdir()
    return tmp_path


@pytest.fixture()
def fake_unshare(tmp_path: Path) -> str:
    """A real, executable stand-in for the unshare binary.

    The stub ignores the namespace flags and execs the wrapped command,
    so the enforcement path can be exercised on any POSIX platform
    (Linux CI, macOS runners, containers) without assuming a
    platform-provided /usr/bin/unshare binary.
    """
    binary = tmp_path / "unshare"
    binary.write_text(
        "#!/bin/sh\n"
        "while [ \"$#\" -gt 0 ] && [ \"$1\" != \"--\" ]; do shift; done\n"
        "shift\n"
        "exec \"$@\"\n",
        encoding="utf-8")
    binary.chmod(0o755)
    return str(binary)


def _write(root: Path, item: tuple) -> Path:
    name, content = item
    path = root / "scripts" / name
    path.write_text(content, encoding="utf-8")
    return path


class TestStreamCapture:
    def test_stdout_stderr_and_exit_code_captured_separately(
            self, skill_root):
        _write(skill_root, ECHOER)
        outcome = run_script(skill_root, "scripts/echo.sh", [])
        assert outcome.exit_code == 3
        assert "out-line" in outcome.stdout
        assert "err-line" in outcome.stderr
        assert outcome.stdout != outcome.stderr

    def test_duration_is_measured(self, skill_root):
        _write(skill_root, ECHOER)
        outcome = run_script(skill_root, "scripts/echo.sh", [])
        assert outcome.duration_ms >= 0

    def test_argv_is_passed_to_the_script(self, skill_root):
        script = _write(
            skill_root,
            ("args.sh", "#!/bin/sh\nfor a in \"$@\"; do echo \"[$a]\"; done\n"))
        outcome = run_script(skill_root, "scripts/args.sh",
                              ["--sample", "fixture.json"])
        assert "[--sample]" in outcome.stdout
        assert "[fixture.json]" in outcome.stdout

    def test_python_script_without_shebang_runs_via_interpreter(
            self, skill_root):
        path = skill_root / "scripts" / "check.py"
        path.write_text("import sys\nprint('TIER:', 'high')\n"
                        "sys.exit(0)\n", encoding="utf-8")
        outcome = run_script(skill_root, "scripts/check.py", [])
        assert outcome.exit_code == 0
        assert "TIER: high" in outcome.stdout


class TestTimeout:
    def test_timeout_kills_process_group_with_e406(self, skill_root):
        _write(skill_root, SLOW)
        outcome = run_script(skill_root, "scripts/slow.sh", [],
                             SandboxPolicy(timeout_s=1))
        assert outcome.timed_out
        assert outcome.exit_code is None
        assert any("timeout" in note for note in outcome.notes)

    def test_timeout_hard_cap_is_30_seconds(self, skill_root):
        _write(skill_root, SLOW)
        outcome = run_script(skill_root, "scripts/slow.sh", [],
                             SandboxPolicy(timeout_s=300))
        # the policy request above 30s is clamped: the 2s sleep must
        # finish well under the 30s cap instead of waiting 300s
        assert not outcome.timed_out
        assert outcome.duration_ms < 20_000


class TestHomeIsolation:
    def test_home_is_fresh_and_temporary(self, skill_root, monkeypatch):
        monkeypatch.setenv("SENTINEL", "leak")
        _write(skill_root, PROBER)
        outcome = run_script(skill_root, "scripts/probe.sh", [])
        home_reported = outcome.stdout.split("HOME=")[1].splitlines()[0]
        assert home_reported != str(Path.home())
        assert "SENTINEL=missing" in outcome.stdout

    def test_environment_is_whitelisted_not_inherited(self, skill_root,
                                                     monkeypatch):
        monkeypatch.setenv("SENTINEL", "leak")
        _write(skill_root, PROBER)
        outcome = run_script(skill_root, "scripts/probe.sh", [])
        assert "leak" not in outcome.stdout

    def test_script_writes_only_inside_its_temp_home(self, skill_root):
        script = _write(
            skill_root,
            ("toucher.sh", "#!/bin/sh\ntouch \"$HOME/marker\"\nexit 0\n"))
        home_before = str(Path.home())
        marker = Path(home_before) / "marker"
        marker.unlink(missing_ok=True)
        run_script(skill_root, "scripts/toucher.sh", [])
        assert not marker.exists()


class TestOutputCap:
    def test_output_over_cap_is_truncated(self, skill_root):
        _write(skill_root, BIGPRINT)
        outcome = run_script(skill_root, "scripts/bigprint.sh", [],
                             SandboxPolicy(output_cap_bytes=100))
        assert outcome.truncated
        assert len(outcome.stdout) <= 101
        assert any("capped" in note for note in outcome.notes)

    def test_output_under_cap_is_intact(self, skill_root):
        _write(skill_root, ECHOER)
        outcome = run_script(skill_root, "scripts/echo.sh", [])
        assert not outcome.truncated


class TestNetworkPolicy:
    def test_network_is_denied_and_enforced_when_unshare_exists(
            self, skill_root, monkeypatch, fake_unshare):
        monkeypatch.setattr(sandbox, "_UNSHARE_CACHE",
                           {"unshare": fake_unshare})
        _write(skill_root, ECHOER)
        outcome = run_script(skill_root, "scripts/echo.sh", [])
        assert outcome.network == "denied-enforced"
        assert outcome.exit_code == 3  # child really ran through the wrapper

    def test_network_degrades_with_recorded_note(self, skill_root,
                                                monkeypatch):
        monkeypatch.setattr(sandbox, "_UNSHARE_CACHE",
                           {"unshare": None})
        _write(skill_root, ECHOER)
        outcome = run_script(skill_root, "scripts/echo.sh", [])
        assert outcome.network == "denied-best-effort"
        assert any("best-effort" in note for note in outcome.notes)

    def test_allow_network_skips_the_wrapper(self, skill_root,
                                             monkeypatch, fake_unshare):
        monkeypatch.setattr(sandbox, "_UNSHARE_CACHE",
                           {"unshare": fake_unshare})
        _write(skill_root, ECHOER)
        outcome = run_script(skill_root, "scripts/echo.sh", [],
                             SandboxPolicy(allow_network=True))
        assert outcome.network == "allowed"

    def test_actual_network_is_blocked_in_this_environment(self, skill_root):
        """Real-scenario check: a network call inside the sandbox fails."""
        if sandbox.detect_unshare() is None:
            pytest.skip("network namespace enforcement unavailable here")
        script = _write(
            skill_root,
            ("net.sh",
             "#!/bin/sh\nif getent hosts example.com >/dev/null 2>&1; "
             "then echo RESOLVED; else echo BLOCKED; fi\n"))
        outcome = run_script(skill_root, "scripts/net.sh", [])
        assert "BLOCKED" in outcome.stdout


class TestUnresolvableScripts:
    def test_missing_script_raises_e405(self, skill_root):
        with pytest.raises(HarnessError) as exc:
            run_script(skill_root, "scripts/ghost.sh", [])
        assert exc.value.code == "E405"

    def test_traversal_script_raises_e405(self, skill_root):
        _write(skill_root, ECHOER)
        with pytest.raises(HarnessError) as exc:
            run_script(skill_root, "../echo.sh", [])
        assert exc.value.code == "E405"

    def test_absolute_script_raises_e405(self, skill_root):
        with pytest.raises(HarnessError) as exc:
            run_script(skill_root, "/bin/echo", [])
        assert exc.value.code == "E405"


class TestDetection:
    def test_detect_unshare_returns_binary_or_none(self):
        result = detect_unshare()
        assert result is None or Path(str(result)).is_file()
        # detection is cached afterwards
        assert detect_unshare() == result


class TestRelativeRootRegression:
    """Regression: a relative skill root (as `packforge test --pack-dir
    pack` passes it) must resolve the script absolutely, not against
    the sandbox cwd twice."""

    def test_relative_skill_root_runs_the_script(self, tmp_path,
                                                 monkeypatch):
        root = tmp_path / "pack" / "skills" / "demo"
        (root / "scripts").mkdir(parents=True)
        script = root / "scripts" / "hello.sh"
        script.write_text("#!/bin/sh\necho hello-relative\n", "utf-8")
        monkeypatch.chdir(tmp_path)  # user runs from the repo root
        outcome = run_script(Path("pack/skills/demo"),
                             "scripts/hello.sh", [])
        assert outcome.exit_code == 0
        assert "hello-relative" in outcome.stdout
