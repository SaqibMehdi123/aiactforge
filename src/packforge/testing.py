"""Test harness (SRS FR-TEST-1..5; SDS listings 3 and 6, module M3).

Parses the closed test grammar ``tests/<skill>.test.yaml``, executes its
three check types (:class:`BodySections`, file-exists, script-run under
the sandbox), and reports a machine-readable :class:`TestReport`.

Grammar (SDS listing 3)::

    skill: <skill-name>
    checks:
      - type: body-sections
        required: [Overview, "When to use this skill", Instructions, Output]
      - type: file-exists
        path: references/<file>
      - type: script-run
        script: scripts/<script>
        argv: [arg, ...]
        expect_exit: 0
        expect_stdout_contains: substring
        expect_stderr_not_contains: substring
        timeout_s: 30

The grammar is closed on purpose: a harness that meets an unknown check
type or key fails loudly (E400/E403) instead of half-understanding the
file. New check types enter through a versioned grammar extension.

Error code range: E4xx (see errors.py).
"""

from __future__ import annotations

import re
import time
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

from .errors import HarnessError
from .model import Skill, SkillPack
from .sandbox import SandboxPolicy, ScriptOutcome, run_script

TEST_DIR = "tests"
TEST_FILE_SUFFIX = ".test.yaml"

#: Allowed keys per check type (closed grammar, SDS 3.3).
CHECK_KEYS: dict[str, frozenset[str]] = {
    "body-sections": frozenset({"type", "required"}),
    "file-exists": frozenset({"type", "path"}),
    "script-run": frozenset(
        {
            "type",
            "script",
            "argv",
            "expect_exit",
            "expect_stdout_contains",
            "expect_stderr_not_contains",
            "timeout_s",
        }
    ),
}

STATUS_PASS = "pass"
STATUS_FAIL = "fail"
STATUS_SKIPPED = "skipped"


# ---------------------------------------------------------------- model
@dataclass(frozen=True)
class CheckResult:
    """One executed check (or a harness-level failure for a skill)."""

    skill: str
    check: str
    status: str
    detail: str = ""
    code: str | None = None
    duration_ms: int = 0
    extra: tuple[tuple[str, Any], ...] = ()

    def to_dict(self) -> dict[str, object]:
        out = {
            "skill": self.skill,
            "check": self.check,
            "status": self.status,
            "detail": self.detail,
            "duration_ms": self.duration_ms,
        }
        if self.code:
            out["code"] = self.code
        for key, value in self.extra:
            out[key] = value
        return out


@dataclass(frozen=True)
class TestReport:
    """Aggregated suite results (FR-TEST-5)."""

    #: not a pytest class despite the leading 'Test'
    __test__ = False

    results: tuple[CheckResult, ...] = field(default=())

    @property
    def passed(self) -> bool:
        return all(r.status != STATUS_FAIL for r in self.results)

    @property
    def summary(self) -> dict[str, int]:
        return {
            "passed": sum(1 for r in self.results if r.status == STATUS_PASS),
            "failed": sum(1 for r in self.results if r.status == STATUS_FAIL),
            "skipped": sum(1 for r in self.results if r.status == STATUS_SKIPPED),
        }

    def to_json(self) -> dict[str, object]:
        """Machine-readable form (Listing 8 contract)."""
        return {"summary": self.summary, "results": [r.to_dict() for r in self.results]}

    def to_text(self) -> str:
        """Human summary with per-skill totals (FR-TEST-5)."""
        skills: dict[str, list[CheckResult]] = {}
        for result in self.results:
            skills.setdefault(result.skill, []).append(result)
        lines = [
            "packforge test — "
            f"{self.summary['passed']} passed, "
            f"{self.summary['failed']} failed, "
            f"{self.summary['skipped']} skipped"
        ]
        for name in sorted(skills):
            group = skills[name]
            failed = sum(1 for r in group if r.status == STATUS_FAIL)
            verdict = "ok" if not failed else "FAIL"
            lines.append(
                f"  {name}: {len(group) - failed}/{len(group)} passed [{verdict}]"
            )
            for result in group:
                if result.status == STATUS_FAIL:
                    loc = f" ({result.code})" if result.code else ""
                    lines.append(f"    fail: {result.check}{loc}: {result.detail}")
        return "\n".join(lines)


# --------------------------------------------------------------- grammar
@dataclass(frozen=True)
class TestSpec:
    """Parsed contents of one tests/<skill>.test.yaml file."""

    skill: str
    checks: tuple[Mapping[str, Any], ...]
    source: Path


def parse_test_file(path: Path) -> TestSpec:
    """Parse and grammar-check one test file.

    Raises:
        HarnessError: ``E403`` malformed YAML or shape, ``E400`` unknown
            check type, ``E404`` a check without a single expectation.
    """
    try:
        parsed = yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        raise HarnessError(
            f"malformed test file: {exc}", code="E403", file=str(path)
        ) from None
    if not isinstance(parsed, dict):
        raise HarnessError("test file must be a mapping", code="E403", file=str(path))
    skill = parsed.get("skill")
    if not isinstance(skill, str) or not skill:
        raise HarnessError(
            "test file needs a 'skill:' field", code="E403", file=str(path)
        )
    checks = parsed.get("checks")
    if not isinstance(checks, list) or not checks:
        raise HarnessError(
            "test file needs a non-empty 'checks:' list", code="E403", file=str(path)
        )
    for check in checks:
        _grammar_check(check, path)
    return TestSpec(skill=skill, checks=tuple(checks), source=path)


def _grammar_check(check: Any, path: Path) -> None:
    if not isinstance(check, dict):
        raise HarnessError("each check must be a mapping", code="E403", file=str(path))
    kind = check.get("type")
    if kind not in CHECK_KEYS:
        raise HarnessError(
            f"unknown check type {kind!r}; the grammar is closed to "
            f"{', '.join(CHECK_KEYS)} (E400, SDS 3.3)",
            code="E400",
            file=str(path),
        )
    unknown = set(check) - CHECK_KEYS[kind]
    if unknown:
        raise HarnessError(
            f"unknown keys {sorted(unknown)} for check type {kind!r}; "
            "the grammar is closed (SDS 3.3)",
            code="E403",
            file=str(path),
        )
    _expectation_check(check, path)


def _expectation_check(check: Mapping[str, Any], path: Path) -> None:
    """FR-TEST-3: every check asserts at least one expectation."""
    if check["type"] == "body-sections":
        required = check.get("required")
        if not isinstance(required, list) or not required:
            raise HarnessError(
                "body-sections needs a non-empty 'required:' list",
                code="E404",
                file=str(path),
            )
    elif check["type"] == "file-exists":
        if not isinstance(check.get("path"), str) or not check["path"]:
            raise HarnessError(
                "file-exists needs a 'path:' value", code="E404", file=str(path)
            )
    else:  # script-run
        keys = ("expect_exit", "expect_stdout_contains", "expect_stderr_not_contains")
        if not any(k in check and check[k] is not None for k in keys):
            raise HarnessError(
                "script-run needs at least one of expect_exit, "
                "expect_stdout_contains, expect_stderr_not_contains",
                code="E404",
                file=str(path),
            )


# --------------------------------------------------------------- checks
def _fail(
    skill: str,
    check: str,
    detail: str,
    *,
    code: str | None = None,
    duration_ms: int = 0,
    extra: tuple[tuple[str, Any], ...] = (),
) -> CheckResult:
    return CheckResult(
        skill,
        check,
        STATUS_FAIL,
        detail,
        code=code,
        duration_ms=duration_ms,
        extra=extra,
    )


def _pass(
    skill: str,
    check: str,
    detail: str,
    *,
    duration_ms: int = 0,
    extra: tuple[tuple[str, Any], ...] = (),
) -> CheckResult:
    return CheckResult(
        skill, check, STATUS_PASS, detail, duration_ms=duration_ms, extra=extra
    )


def _headings(body: str) -> set[str]:
    found: set[str] = set()
    for line in body.splitlines():
        stripped = line.strip()
        if stripped.startswith("#"):
            found.add(re.sub(r"^#+\s*", "", stripped).strip())
    return found


def _run_body_sections(skill: Skill, check: Mapping[str, Any]) -> CheckResult:
    required = [str(item) for item in check["required"]]
    present = _headings(skill.body)
    missing = [item for item in required if item not in present]
    if missing:
        return _fail(
            skill.name, "body-sections", "missing sections: " + ", ".join(missing)
        )
    return _pass(
        skill.name, "body-sections", f"{len(required)} required sections present"
    )


def _run_file_exists(skill: Skill, check: Mapping[str, Any]) -> CheckResult:
    rel = check["path"]
    if Path(rel).is_absolute() or ".." in Path(rel).parts:
        return _fail(
            skill.name,
            "file-exists",
            f"path escapes the skill root: {rel!r}",
            code="E405",
        )
    target = skill.path.joinpath(*Path(rel).parts)
    if target.is_file():
        return _pass(skill.name, "file-exists", f"{rel} present")
    return _fail(skill.name, "file-exists", f"{rel} does not exist")


def _run_script(
    skill: Skill, check: Mapping[str, Any], policy: SandboxPolicy
) -> CheckResult:
    started = time.monotonic()
    script_rel = check["script"]
    try:
        outcome: ScriptOutcome = run_script(
            skill.path,
            script_rel,
            check.get("argv", []) or [],
            SandboxPolicy(
                timeout_s=float(check.get("timeout_s", 30) or 30),
                allow_network=policy.allow_network,
                output_cap_bytes=policy.output_cap_bytes,
            ),
        )
    except HarnessError as exc:
        return _fail(
            skill.name,
            "script-run",
            exc.detail,
            code=exc.code,
            duration_ms=int((time.monotonic() - started) * 1000),
        )

    extra = (("exit_code", outcome.exit_code),)
    notes = "; ".join(outcome.notes)
    if outcome.network == "denied-best-effort":
        notes = (
            notes + "; " if notes else ""
        ) + "network denial best-effort (no user namespaces)"
    if outcome.timed_out:
        return _fail(
            skill.name,
            "script-run",
            f"timeout: {notes}",
            code="E406",
            duration_ms=outcome.duration_ms,
            extra=extra,
        )
    failures: list[str] = []
    if (
        check.get("expect_exit") is not None
        and outcome.exit_code != check["expect_exit"]
    ):
        failures.append(
            f"exit code {outcome.exit_code} != expected {check['expect_exit']}"
        )
    if (
        check.get("expect_stdout_contains") is not None
        and check["expect_stdout_contains"] not in outcome.stdout
    ):
        failures.append(f"stdout missing {check['expect_stdout_contains']!r}")
    if (
        check.get("expect_stderr_not_contains") is not None
        and check["expect_stderr_not_contains"] in outcome.stderr
    ):
        failures.append(
            f"stderr unexpectedly contains {check['expect_stderr_not_contains']!r}"
        )
    if failures:
        detail = "; ".join(failures)
        if notes:
            detail += f" ({notes})"
        return _fail(
            skill.name,
            "script-run",
            detail,
            duration_ms=outcome.duration_ms,
            extra=extra,
        )
    return _pass(
        skill.name,
        "script-run",
        f"script ok in {outcome.duration_ms} ms" + (f" ({notes})" if notes else ""),
        duration_ms=outcome.duration_ms,
        extra=extra,
    )


def _run_check(
    skill: Skill, check: Mapping[str, Any], policy: SandboxPolicy
) -> CheckResult:
    kind = check["type"]
    if kind == "body-sections":
        return _run_body_sections(skill, check)
    if kind == "file-exists":
        return _run_file_exists(skill, check)
    if kind == "script-run":
        return _run_script(skill, check, policy)
    # parse_test_file already rejects unknown types; unreachable guard.
    return _fail(skill.name, kind, "unknown check type", code="E400")


# --------------------------------------------------------------- suites
def _skill_test_path(pack: SkillPack, skill_name: str) -> Path:
    return pack.pack_dir / TEST_DIR / f"{skill_name}{TEST_FILE_SUFFIX}"


def run_tests(
    pack: SkillPack,
    *,
    integration: bool = False,
    allow_network: bool = False,
    policy: SandboxPolicy | None = None,
) -> TestReport:
    """Run the pack's own suites (FR-TEST-1..5).

    Every skill must ship ``tests/<skill>.test.yaml``; a missing file is
    a harness failure (E402), not a skip, so no skill ships untested.

    Args:
        pack: loaded canonical pack.
        integration: also build every platform target and re-parse each
            exported artifact (FR-TEST-4).
        allow_network: escape hatch for packs whose scripts genuinely
            need network; default is the hardened posture.
        policy: sandbox knobs; defaults are the hardened posture.

    Returns:
        The aggregated :class:`TestReport`.
    """
    box = policy or SandboxPolicy(allow_network=allow_network)
    results: list[CheckResult] = []

    for skill in pack.skills:
        test_path = _skill_test_path(pack, skill.name)
        if not test_path.is_file():
            results.append(
                _fail(
                    skill.name,
                    "test-file",
                    f"no test file at tests/{skill.name}{TEST_FILE_SUFFIX}; "
                    "every skill ships one (FR-TEST-1)",
                    code="E402",
                )
            )
            continue
        try:
            spec = parse_test_file(test_path)
        except HarnessError as exc:
            results.append(_fail(skill.name, "test-file", exc.detail, code=exc.code))
            continue
        if spec.skill != skill.name:
            results.append(
                _fail(
                    skill.name,
                    "test-file",
                    f"test file declares skill {spec.skill!r} but serves "
                    f"{skill.name!r}",
                    code="E401",
                )
            )
            continue
        # Dependency order (SDS 4.3): file-exists before script-run.
        ordered = sorted(
            spec.checks, key=lambda c: 0 if c["type"] != "script-run" else 1
        )
        for check in ordered:
            results.append(_run_check(skill, check, box))

    if integration:
        results.extend(_integration_round_trip(pack))
    return TestReport(tuple(results))


# ----------------------------------------------------- integration mode
def _integration_round_trip(pack: SkillPack) -> list[CheckResult]:
    """FR-TEST-4: build every target, re-parse every exported artifact."""
    results: list[CheckResult] = []
    try:
        from .platforms import build_targets  # module M4
    except ImportError:  # pragma: no cover - M4 always present at G3
        results.append(
            CheckResult(
                "(integration)",
                "integration",
                STATUS_SKIPPED,
                "exporters not available yet",
            )
        )
        return results
    import tempfile

    with tempfile.TemporaryDirectory(prefix="packforge-itest-") as tmp:
        outcome = build_targets(pack, "all", Path(tmp))
        for export in outcome.results:
            for skill_md in sorted(export.root.rglob("SKILL.md")):
                skill_dir = skill_md.parent
                name = skill_dir.name
                from .loader import load_skill_dir
                from .schema import validate_skill

                try:
                    skill = load_skill_dir(skill_dir)
                    findings = validate_skill(skill, strict=True)
                except Exception as exc:  # loader contract breach
                    results.append(
                        _fail(
                            name,
                            "integration",
                            f"{export.target}: re-parse failed: {exc}",
                            code="E500",
                        )
                    )
                    continue
                if findings:
                    detail = "; ".join(f"{f.code}: {f.detail}" for f in findings)
                    results.append(
                        _fail(
                            name,
                            "integration",
                            f"{export.target}: re-validation failed: {detail}",
                            code="E500",
                        )
                    )
                else:
                    results.append(
                        _pass(
                            name,
                            "integration",
                            f"{export.target}: round trip re-validated",
                        )
                    )
    return results
