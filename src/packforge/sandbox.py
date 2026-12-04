# -*- coding: utf-8 -*-
"""Script sandbox (SRS FR-TEST-2; SDS chapter 8, module M3).

Every script test case executes through :func:`run_script`, the security
boundary of the toolchain:

* fixed working directory at the skill root;
* a fresh, throwaway HOME (and TMPDIR) per execution;
* environment rebuilt from a whitelist, never inherited wholesale;
* network access denied by default, enforced with an unprivileged user
  + network namespace (``unshare --user --map-root-user --net``) when
  the platform provides it, with an explicitly recorded best-effort
  fallback elsewhere;
* hard wall-clock timeout (default and cap: 30 seconds) that kills the
  whole process group;
* captured output capped at :data:`OUTPUT_CAP_BYTES` (the child's own
  file writes are capped by an ``ulimit -f`` wrapper in the same units).

Error code range: E4xx (see errors.py).
"""
from __future__ import annotations

import os
import shlex
import shutil
import subprocess
import tempfile
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

from .errors import HarnessError

#: Default and hard cap for wall-clock seconds (FR-TEST-2).
DEFAULT_TIMEOUT_S = 30.0
HARD_TIMEOUT_CAP_S = 30.0

#: Retained stdout/stderr cap per execution (Table 6: output cap).
OUTPUT_CAP_BYTES = 1024 * 1024

#: Environment variables passed through from the parent, plus the
#: freshly built HOME/TMPDIR. Everything else is dropped.
ENV_WHITELIST = ("PATH", "LANG", "LC_ALL", "TZ", "PYTHONIOENCODING")

#: ulimit -f works in 512-byte blocks on POSIX.
_FSIZE_BLOCK = 512

_UNSHARE_CACHE: Dict[str, Optional[str]] = {}


@dataclass(frozen=True)
class SandboxPolicy:
    """Knobs of the sandbox; defaults are the hardened posture."""

    timeout_s: float = DEFAULT_TIMEOUT_S
    allow_network: bool = False
    output_cap_bytes: int = OUTPUT_CAP_BYTES


@dataclass(frozen=True)
class ScriptOutcome:
    """Result of one sandboxed execution."""

    exit_code: Optional[int]
    stdout: str
    stderr: str
    duration_ms: int
    timed_out: bool = False
    truncated: bool = False
    network: str = "denied-enforced"
    notes: Tuple[str, ...] = field(default=())


class _Home:
    """Fresh HOME/TMPDIR pair cleaned up after execution."""

    def __init__(self) -> None:
        self._dir = Path(tempfile.mkdtemp(prefix="packforge-home-"))

    def path(self) -> Path:
        return self._dir

    def cleanup(self) -> None:
        shutil.rmtree(self._dir, ignore_errors=True)


def detect_unshare() -> Optional[str]:
    """Return the unshare binary path if user+net namespaces are usable.

    Result is cached; ``None`` means the platform (or this process's
    container) does not allow unprivileged user namespaces, and the
    network policy degrades to an env-sanitised best effort.
    """
    if "unshare" in _UNSHARE_CACHE:
        return _UNSHARE_CACHE["unshare"]
    binary = shutil.which("unshare")
    if binary is None:
        _UNSHARE_CACHE["unshare"] = None
        return None
    try:
        probe = subprocess.run(
            [binary, "--user", "--map-root-user", "--net", "/bin/true"],
            capture_output=True, timeout=10)
        ok = probe.returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        ok = False
    _UNSHARE_CACHE["unshare"] = binary if ok else None
    return _UNSHARE_CACHE["unshare"]


def _interpreter(script: Path, argv: Sequence[str]) -> List[str]:
    """Choose the runner for a script (shebang, or suffix fallback).

    A shebang script without the exec bit is executed through its
    declared interpreter (parsed like the kernel would), so freshly
    written test scripts run without a chmod side effect.
    """
    try:
        head = script.read_bytes()[:64]
    except OSError:
        head = b""
    if head.startswith(b"#!"):
        shebang = head.splitlines()[0][2:].decode("utf-8",
                                                 "replace").strip()
        parts = shlex.split(shebang)
        if parts:
            return [*parts, str(script), *argv]
        return [str(script), *argv]
    suffix = script.suffix.lower()
    if suffix == ".py":
        return [_python(), str(script), *argv]
    if suffix in (".sh", ".bash", ""):
        return ["sh", str(script), *argv]
    return [str(script), *argv]


def _python() -> str:
    return os.environ.get("PACKFORGE_PYTHON", "") or "python3"


def _wrapped_command(script: Path, argv: Sequence[str],
                      policy: SandboxPolicy) -> List[str]:
    """Full command: [unshare] sh -c 'ulimit; exec' runner args."""
    inner = _interpreter(script, list(argv))
    blocks = max(1, int(policy.output_cap_bytes // _FSIZE_BLOCK))
    shell = f"ulimit -f {blocks} 2>/dev/null; exec \"$@\""
    command = ["/bin/sh", "-c", shell, "packforge-sandbox", *inner]
    if not policy.allow_network:
        unshare = detect_unshare()
        if unshare:
            command = [unshare, "--user", "--map-root-user", "--net",
                       "--", *command]
    return command


def _build_env(home: Path) -> Dict[str, str]:
    env: Dict[str, str] = {"HOME": str(home), "TMPDIR": str(home)}
    for key in ENV_WHITELIST:
        if key in os.environ:
            env[key] = os.environ[key]
    env.setdefault("PATH", "/usr/bin:/bin")
    env.setdefault("PYTHONIOENCODING", "utf-8")
    return env


def run_script(skill_root: Path, script_rel: str, argv: Sequence[str],
               policy: SandboxPolicy = SandboxPolicy()) -> ScriptOutcome:
    """Execute one bundled script under the sandbox and capture all.

    Args:
        skill_root: directory the script is relative to (and its cwd).
        script_rel: script path relative to the skill root.
        argv: literal arguments after the script.
        policy: timeout / network / cap knobs (all hardened by default).

    Raises:
        HarnessError: ``E405`` when the script cannot be resolved
            (missing, absolute or escaping the skill root).
    """
    root = Path(skill_root).absolute()
    script = root / script_rel
    if (Path(script_rel).is_absolute()
            or ".." in Path(script_rel).parts
            or not script.is_file()):
        raise HarnessError(
            f"script not resolvable inside the skill: {script_rel!r}",
            code="E405", file=str(root))

    timeout_s = min(max(1.0, float(policy.timeout_s)),
                    HARD_TIMEOUT_CAP_S)
    home = _Home()
    notes: List[str] = []
    network = "allowed" if policy.allow_network else "denied-enforced"
    if not policy.allow_network and detect_unshare() is None:
        network = "denied-best-effort"
        notes.append("user namespaces unavailable: network denial is "
                     "best-effort (sanitised environment only)")
    command = _wrapped_command(script, argv, policy)

    started = time.monotonic()
    try:
        proc = subprocess.Popen(
            command, cwd=str(root), env=_build_env(home.path()),
            stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            start_new_session=True)
    except OSError as exc:
        home.cleanup()
        raise HarnessError(f"cannot start script: {exc}", code="E405",
                          file=str(script)) from None
    try:
        out, err = proc.communicate(timeout=timeout_s)
        timed_out = False
    except subprocess.TimeoutExpired:
        timed_out = True
        try:
            os.killpg(proc.pid, 15)
        except OSError:
            proc.kill()
        out, err = proc.communicate()
    duration_ms = int((time.monotonic() - started) * 1000)
    home.cleanup()

    cap = policy.output_cap_bytes
    stdout = out[:cap + 1].decode("utf-8", "replace")
    stderr = err[:cap + 1].decode("utf-8", "replace")
    truncated = len(out) > cap or len(err) > cap
    if truncated:
        notes.append(f"output capped at {cap} bytes (FR-TEST-2)")
    if timed_out:
        notes.append(f"exceeded the {timeout_s:.0f}s wall-clock timeout; "
                     "process group killed (FR-TEST-2)")
    return ScriptOutcome(
        exit_code=None if timed_out else proc.returncode,
        stdout=stdout, stderr=stderr, duration_ms=duration_ms,
        timed_out=timed_out, truncated=truncated, network=network,
        notes=tuple(notes),
    )
