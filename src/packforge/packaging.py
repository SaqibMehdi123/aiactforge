"""Packaging: seal a verified build into dist/ (SRS FR-PACK-1..4; M5).

The release step refuses to package a pack that fails lint or tests
(FR-PACK-4), then seals the four platform trees into per-platform ZIP
archives with SHA-256 checksums, a machine-readable ``manifest.json``
(pack version, generation timestamp, skill versions, platform targets,
model-compatibility matrix) and an appended CHANGELOG entry.

Determinism (FR-PACK-2, NFR-4): identical inputs produce identical
artifacts — sorted enumeration, fixed timestamps and fixed compression
come from :mod:`packforge.ziputil`; the ``generated_at`` timestamp lives
only in ``manifest.json``, which is metadata about the run and never
part of the sealed artifacts or SHA256SUMS, so two runs of the same
input yield byte-identical archives and checksums.

Error code range: E6xx (see errors.py).
"""

from __future__ import annotations

import hashlib
import json
import re
import subprocess
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

from .lint import Finding, run_lint
from .loader import load_pack
from .model import SkillPack
from .platforms import ALL_TARGETS, build_targets
from .testing import run_tests
from .ziputil import write_zip

#: Official SemVer 2.0.0 pattern (FR-PACK-2).
SEMVER_RE = re.compile(
    r"^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)"
    r"(?:-((?:0|[1-9]\d*|\d*[a-zA-Z-][0-9a-zA-Z-]*)"
    r"(?:\.(?:0|[1-9]\d*|\d*[a-zA-Z-][0-9a-zA-Z-]*))*))?"
    r"(?:\+([0-9a-zA-Z-]+(?:\.[0-9a-zA-Z-]+)*))?$"
)

CONVENTIONAL_RE = re.compile(
    r"^(feat|fix|docs|refactor|perf|test|chore)"
    r"(\([a-z0-9-]+\))?(!)?:",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class PackageOutcome:
    """Result of a package run: either blocked with reasons, or sealed.

    Attributes:
        blocked:  True when FR-PACK-4 refused the release.
        reasons:  the findings that caused the refusal.
        dist_dir: the sealed dist/ directory when not blocked.
        artifacts: [{file, sha256, bytes}] for every sealed archive.
        summary:  machine-readable summary for the JSON output.
    """

    blocked: bool
    reasons: tuple[Finding, ...] = ()
    dist_dir: Path | None = None
    artifacts: tuple[dict[str, object], ...] = ()
    summary: dict[str, object] = field(default_factory=dict)


# ------------------------------------------------------------- helpers
def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _semver_reasons(pack: SkillPack) -> list[Finding]:
    """FR-PACK-2: pack and per-skill versions follow SemVer."""
    reasons: list[Finding] = []
    version = pack.manifest.get("version")
    if not isinstance(version, str) or not SEMVER_RE.match(version):
        reasons.append(
            Finding(
                "E602",
                "error",
                "manifest.yaml",
                f"pack version {version!r} is not semantic versioning",
            )
        )
    for entry in pack.manifest.get("skills", []) or []:
        if not isinstance(entry, dict):
            continue
        skill_version = entry.get("version")
        if not isinstance(skill_version, str) or not SEMVER_RE.match(skill_version):
            reasons.append(
                Finding(
                    "E602",
                    "error",
                    "manifest.yaml",
                    f"skill {entry.get('name')!r} version {skill_version!r} "
                    "is not semantic versioning",
                )
            )
    return reasons


def _test_reasons(pack: SkillPack) -> tuple[list[Finding], dict[str, int]]:
    report = run_tests(pack)
    reasons: list[Finding] = []
    for result in report.results:
        if result.status != "fail":
            continue
        reasons.append(
            Finding(
                result.code or "E601",
                "error",
                f"tests/{result.skill}.test.yaml",
                f"{result.check}: {result.detail}",
            )
        )
    return reasons, report.summary


def _git_changelog(pack_dir: Path) -> list[str]:
    """Conventional-commit style subjects from the surrounding repo."""
    try:
        probe = subprocess.run(
            ["git", "-C", str(pack_dir), "rev-parse", "--is-inside-work-tree"],
            capture_output=True,
            timeout=10,
            text=True,
        )
        if probe.returncode != 0 or probe.stdout.strip() != "true":
            return []
        log = subprocess.run(
            ["git", "-C", str(pack_dir), "log", "-n", "40", "--pretty=%s"],
            capture_output=True,
            timeout=10,
            text=True,
        )
        subjects = [line.strip() for line in log.stdout.splitlines() if line]
        return [s for s in subjects if CONVENTIONAL_RE.match(s)][:10]
    except (OSError, subprocess.SubprocessError):
        return []


def _write_changelog(dist: Path, pack: SkillPack) -> Path:
    """Append a versioned entry derived from conventional commits."""
    changelog = dist / "CHANGELOG.md"
    version = str(pack.manifest.get("version", "unknown"))
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    lines = [f"## {version} — {today}", ""]
    commits = _git_changelog(pack.pack_dir)
    if commits:
        lines += [f"- {commit}" for commit in commits]
    else:
        lines.append(f"- Release {version} of {pack.manifest.get('pack')}.")
    entry = "\n".join(lines) + "\n"
    if changelog.exists():
        existing = changelog.read_text(encoding="utf-8")
        if not existing.startswith(f"## {version} —"):
            changelog.write_text(entry + "\n" + existing, encoding="utf-8")
    else:
        changelog.write_text("# Changelog\n\n" + entry, encoding="utf-8")
    return changelog


# ---------------------------------------------------------------- API
def package(
    pack_dir: Path, out_dir: Path, *, skip_tests: bool = False
) -> PackageOutcome:
    """Lint, test, build and seal a pack into ``out_dir`` (FR-PACK-1..4).

    The release is refused — nothing written — when lint reports errors,
    tests fail (unless ``skip_tests``), versions are not SemVer or the
    export step reports violations.
    """
    pack = load_pack(Path(pack_dir), strict_knowledge=False)
    out_dir = Path(out_dir)
    reasons: list[Finding] = []

    # 1. lint gate (always on; FR-PACK-4)
    for finding in run_lint(pack):
        if finding.is_error:
            reasons.append(finding)

    # 2. test gate (skippable by explicit flag)
    suite_summary: dict[str, int] = {}
    if not skip_tests:
        test_reasons, suite_summary = _test_reasons(pack)
        reasons.extend(test_reasons)

    # 3. semver gate (FR-PACK-2)
    reasons.extend(_semver_reasons(pack))

    if reasons:
        return PackageOutcome(blocked=True, reasons=tuple(reasons))

    # 4. build every target
    build = build_targets(pack, "all", out_dir)
    for violation in build.violations:
        reasons.append(Finding("E603", "error", "build", violation))
    for result in build.results:
        for violation in result.violations:
            reasons.append(Finding("E603", "error", result.target, violation))
    if reasons:
        return PackageOutcome(blocked=True, reasons=tuple(reasons))

    # 5. seal: per-platform zips + checksums + manifest + changelog
    artifacts: list[dict[str, object]] = []
    for target in ALL_TARGETS:
        tree = out_dir / target
        zip_path = out_dir / f"{target}.zip"
        write_zip(zip_path, tree)
        artifacts.append(
            {
                "file": zip_path.name,
                "sha256": _sha256(zip_path),
                "bytes": zip_path.stat().st_size,
            }
        )

    sums = "\n".join(f"{item['sha256']}  {item['file']}" for item in artifacts) + "\n"
    (out_dir / "SHA256SUMS").write_text(sums, encoding="utf-8")

    skills = [
        {"name": entry.get("name"), "version": entry.get("version")}
        for entry in pack.manifest.get("skills", []) or []
        if isinstance(entry, dict)
    ]
    models = pack.manifest.get("models")
    compatibility = dict.fromkeys(
        models if isinstance(models, list) else [], "unverified"
    )
    manifest_payload = {
        "tool": "packforge",
        "pack": pack.manifest.get("pack"),
        "pack_version": pack.manifest.get("version"),
        "license": pack.manifest.get("license"),
        "licenses": {"default": pack.manifest.get("license"), "clawhub": "MIT-0"},
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "skills": skills,
        "targets": list(ALL_TARGETS),
        "compatibility": compatibility,
        "test_summary": suite_summary,
        "artifacts": artifacts,
    }
    (out_dir / "manifest.json").write_text(
        json.dumps(manifest_payload, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )

    _write_changelog(out_dir, pack)

    return PackageOutcome(
        blocked=False,
        reasons=(),
        dist_dir=out_dir,
        artifacts=tuple(artifacts),
        summary={
            "pack": pack.manifest.get("pack"),
            "version": pack.manifest.get("version"),
            "skills": len(pack.skills),
            "artifacts": len(artifacts),
            "dist": str(out_dir),
        },
    )
