"""Lint engine (SRS FR-LINT-1..3; SDS listing 5, module M2).

Aggregates the M1 schema checks with pack-level structural and content
checks into one pass with a uniform findings model. Every check is a
pure function from a loaded :class:`packforge.model.SkillPack` to a list
of :class:`Finding` objects, registered in :data:`CHECKS` so adding a
check is a one-line change with a mandatory test.

Error code range: E3xx (see errors.py). Schema findings keep their
original E2xx codes so tests and CI can assert one stable vocabulary.
"""

from __future__ import annotations

import os
import re
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from pathlib import Path

from .model import SkillPack
from .schema import validate_skill

SEVERITY_ERROR = "error"
SEVERITY_WARNING = "warning"

#: ClawHub bundle guard per skill (FR-LINT-1 / market research).
BUNDLE_LIMIT_BYTES = 50 * 1024 * 1024
#: SKILL.md body length guidance (FR-LINT-1: warning only).
BODY_LINE_LIMIT = 500

#: Required Markdown sections of the canonical shape (SRS listing 2).
REQUIRED_SECTIONS = ("Overview", "When to use this skill", "Instructions", "Output")

STANDARD_SUBDIRS = ("scripts", "references", "assets")

# Text files that the content scanner reads (placeholders, secrets).
_TEXT_SUFFIXES = {
    ".md",
    ".markdown",
    ".txt",
    ".yaml",
    ".yml",
    ".json",
    ".py",
    ".sh",
    ".bash",
    ".js",
    ".ts",
    ".toml",
    ".csv",
}


# ------------------------------------------------------------ findings
@dataclass(frozen=True)
class Finding:
    """One lint finding with a stable code (SDS listing 5).

    Attributes:
        code:     stable error code (E2xx schema, E3xx lint).
        severity: 'error' or 'warning'.
        file:     path relative to the pack root when possible.
        detail:   human explanation including an excerpt when relevant.
        line:     optional 1-based line number of the offending text.
    """

    code: str
    severity: str
    file: str
    detail: str
    line: int | None = None

    @property
    def is_error(self) -> bool:
        return self.severity == SEVERITY_ERROR

    def to_dict(self) -> dict[str, object]:
        """Machine-readable form used by the JSON output (FR-LINT-5)."""
        out: dict[str, object] = {
            "code": self.code,
            "severity": self.severity,
            "file": self.file,
            "detail": self.detail,
        }
        if self.line is not None:
            out["line"] = self.line
        return out


def _rel(pack: SkillPack, path: Path) -> str:
    """Path relative to the pack root when possible, else absolute."""
    try:
        return str(path.resolve().relative_to(pack.pack_dir.resolve()))
    except ValueError:
        return str(path)


# ------------------------------------------------------------ helpers
def _iter_content_files(pack: SkillPack) -> Iterable[Path]:
    """Every text content file of the pack: skills/** and knowledge/**.

    The pack's own ``tests/`` directory and ``manifest.yaml`` are
    tooling, not content, and are out of the scanner's scope.
    """
    for top in ("skills", "knowledge"):
        root = pack.pack_dir / top
        if root.is_dir():
            for path in sorted(root.rglob("*")):
                if path.is_file() and path.suffix.lower() in _TEXT_SUFFIXES:
                    yield path


def _read_lines(path: Path) -> list[tuple[int, str]]:
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return []
    return list(enumerate(text.splitlines(), start=1))


# ------------------------------------------------------------- checks
def check_structure(pack: SkillPack, *, strict: bool = True) -> list[Finding]:
    """FR-LINT-1: SKILL.md present; standard subfolders are directories.

    The loader silently skips a skill directory without SKILL.md, so
    this check is the only place that flags it (E300).
    """
    findings: list[Finding] = []
    skills_dir = pack.pack_dir / "skills"
    if not skills_dir.is_dir():
        return findings
    for child in sorted(skills_dir.iterdir()):
        if child.is_dir() and not (child / "SKILL.md").is_file():
            findings.append(
                Finding(
                    "E300",
                    SEVERITY_ERROR,
                    f"skills/{child.name}",
                    f"skill directory {child.name!r} has no SKILL.md; the "
                    "loader skips it silently, so the skill would not ship",
                )
            )
    for skill in pack.skills:
        for sub in STANDARD_SUBDIRS:
            target = skill.path / sub
            if target.exists() and not target.is_dir():
                findings.append(
                    Finding(
                        "E301",
                        SEVERITY_ERROR,
                        _rel(pack, skill.skill_md),
                        f"{sub}/ exists but is not a directory in skill {skill.name!r}",
                    )
                )
    return findings


def check_frontmatter(pack: SkillPack, *, strict: bool = True) -> list[Finding]:
    """Schema checks aggregated into the lint pass (keeps E2xx codes)."""
    findings: list[Finding] = []
    for skill in pack.skills:
        for err in validate_skill(skill, strict=strict):
            findings.append(
                Finding(
                    err.code, SEVERITY_ERROR, _rel(pack, skill.skill_md), err.detail
                )
            )
    return findings


def check_body_sections(pack: SkillPack, *, strict: bool = True) -> list[Finding]:
    """FR-LINT-1 body shape: every required section heading present."""
    findings: list[Finding] = []
    for skill in pack.skills:
        lines = [ln.strip() for ln in skill.body.splitlines()]
        headings = {
            re.sub(r"^#+\s*", "", h).strip() for h in lines if h.startswith("#")
        }
        for required in REQUIRED_SECTIONS:
            if required not in headings:
                findings.append(
                    Finding(
                        "E310",
                        SEVERITY_ERROR,
                        _rel(pack, skill.skill_md),
                        f"missing required section {required!r} (canonical "
                        "shape: " + ", ".join(REQUIRED_SECTIONS) + ")",
                    )
                )
    return findings


_LINK_RE = re.compile(r"\]\(([^)\s]+)\)")
_BARE_RE = re.compile(r"(?<![\w./-])((?:scripts|references|assets)/[A-Za-z0-9._/-]+)")


def _candidate_refs(body: str) -> list[str]:
    """Markdown links plus bare standard-subdir path mentions."""
    seen: list[str] = []
    for match in _LINK_RE.findall(body):
        if match.startswith(("http://", "https://", "#", "mailto:")):
            continue
        seen.append(match)
    for match in _BARE_RE.findall(body):
        stripped = match.rstrip(".,;:)")
        if stripped:
            seen.append(stripped)
    return seen


def check_one_level_refs(pack: SkillPack, *, strict: bool = True) -> list[Finding]:
    """FR-LINT-1: file references one level deep and actually existing."""
    findings: list[Finding] = []
    for skill in pack.skills:
        for sub in STANDARD_SUBDIRS:
            target = skill.path / sub
            if target.is_dir():
                for child in target.iterdir():
                    if child.is_dir():
                        findings.append(
                            Finding(
                                "E320",
                                SEVERITY_ERROR,
                                _rel(pack, child),
                                f"{sub}/ must stay one level deep; found "
                                f"subdirectory {child.name!r} (bundled "
                                "files would be invisible to the loader)",
                            )
                        )
        for ref in _candidate_refs(skill.body):
            parts = Path(ref).parts
            depth = len(parts)
            if depth > 2:
                findings.append(
                    Finding(
                        "E321",
                        SEVERITY_ERROR,
                        _rel(pack, skill.skill_md),
                        f"file reference {ref!r} is {depth} levels deep; "
                        "references must stay one level deep",
                    )
                )
                continue
            if parts and parts[0] in STANDARD_SUBDIRS:
                target = skill.path.joinpath(*parts)
                if not target.is_file():
                    findings.append(
                        Finding(
                            "E322",
                            SEVERITY_ERROR,
                            _rel(pack, skill.skill_md),
                            f"body references {ref!r} but the file does not "
                            "exist in the skill bundle",
                        )
                    )
    return findings


def check_scripts_executable(pack: SkillPack, *, strict: bool = True) -> list[Finding]:
    """FR-LINT-1: shipped scripts carry a shebang or the executable bit."""
    findings: list[Finding] = []
    for skill in pack.skills:
        for script in skill.scripts:
            try:
                first = script.read_bytes()[:64]
            except OSError:
                continue
            has_shebang = first.startswith(b"#!")
            is_exec = os.access(script, os.X_OK)
            if not has_shebang and not is_exec:
                findings.append(
                    Finding(
                        "E330",
                        SEVERITY_ERROR,
                        _rel(pack, script),
                        f"script {script.name!r} has neither a shebang nor "
                        "the executable bit; it will not run on install",
                    )
                )
    return findings


def check_bundle_size(pack: SkillPack, *, strict: bool = True) -> list[Finding]:
    """FR-LINT-1: per-skill bundle within the 50 MB guard; body length."""
    findings: list[Finding] = []
    for skill in pack.skills:
        total = sum(p.stat().st_size for p in skill.path.rglob("*") if p.is_file())
        if total > BUNDLE_LIMIT_BYTES:
            findings.append(
                Finding(
                    "E340",
                    SEVERITY_WARNING,
                    f"skills/{skill.name}",
                    f"skill bundle is {total / (1024 * 1024):.1f} MB; the "
                    "ClawHub guard is 50 MB per skill",
                )
            )
        if len(skill.body.splitlines()) > BODY_LINE_LIMIT:
            findings.append(
                Finding(
                    "E341",
                    SEVERITY_WARNING,
                    _rel(pack, skill.skill_md),
                    f"SKILL.md body is {len(skill.body.splitlines())} lines; "
                    f"guidance is {BODY_LINE_LIMIT} (move depth to "
                    "references/ files)",
                )
            )
    return findings


_PLACEHOLDER_RE = re.compile(
    r"(?i)\b(TODO|FIXME|XXX|TBD|PLACEHOLDER|LOREM IPSUM)\b"
    r"|<insert[^>]*>|to be determined"
)
#: Literal marker on the line AFTER a match suppresses the finding.
ALLOW_MARKER = "packforge: allow"

_SECRET_PATTERNS = (
    ("openai-key", re.compile(r"\bsk-[A-Za-z0-9_-]{20,}\b")),
    ("aws-access-key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("github-token", re.compile(r"\bghp_[A-Za-z0-9]{36}\b")),
    ("slack-token", re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b")),
    ("google-key", re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b")),
    ("hex-token", re.compile(r"\b[a-f0-9]{40,}\b")),
    ("jwt", re.compile(r"\beyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.")),
    (
        "secret-assignment",
        re.compile(
            r"(?i)(api[-_ ]?key|secret|token|password)\s*[:=]\s*[\"']?"
            r"[A-Za-z0-9+/_-]{16,}[\"']?\b"
        ),
    ),
)


def _excerpt(line: str) -> str:
    text = line.strip()
    return text[:80] + ("..." if len(text) > 80 else "")


def check_placeholders(pack: SkillPack, *, strict: bool = True) -> list[Finding]:
    """FR-LINT-2: leftover authoring placeholders are errors."""
    findings: list[Finding] = []
    for path in _iter_content_files(pack):
        for lineno, line in _read_lines(path):
            match = _PLACEHOLDER_RE.search(line)
            if match:
                findings.append(
                    Finding(
                        "E350",
                        SEVERITY_ERROR,
                        _rel(pack, path),
                        f"authoring placeholder {match.group(0)!r} in line "
                        f"{lineno}: {_excerpt(line)}",
                        line=lineno,
                    )
                )
    return findings


def check_secrets(pack: SkillPack, *, strict: bool = True) -> list[Finding]:
    """FR-LINT-2: secret-shaped strings are errors (NFR-3).

    A literal ``packforge: allow`` marker on the line after a match is
    the documented escape hatch for legitimate examples, so the check
    stays strict without blocking documentation.
    """
    findings: list[Finding] = []
    for path in _iter_content_files(pack):
        lines = _read_lines(path)
        for index, (lineno, line) in enumerate(lines):
            for name, pattern in _SECRET_PATTERNS:
                match = pattern.search(line)
                if not match:
                    continue
                nxt = lines[index + 1][1] if index + 1 < len(lines) else ""
                if ALLOW_MARKER in nxt:
                    continue
                findings.append(
                    Finding(
                        "E351",
                        SEVERITY_ERROR,
                        _rel(pack, path),
                        f"secret-shaped string ({name}) {match.group(0)[:16]!r}"
                        f" in line {lineno}: {_excerpt(line)}",
                        line=lineno,
                    )
                )
    return findings


def check_unique_names(pack: SkillPack, *, strict: bool = True) -> list[Finding]:
    """FR-LINT-3: skill names are unique on disk and in the manifest."""
    findings: list[Finding] = []
    seen: dict[str, int] = {}
    for skill in pack.skills:
        seen[skill.name] = seen.get(skill.name, 0) + 1
    for name, count in seen.items():
        if count > 1:
            findings.append(
                Finding(
                    "E360",
                    SEVERITY_ERROR,
                    "manifest.yaml",
                    f"skill name {name!r} is used by {count} skill directories",
                )
            )
    manifest_names = [
        name
        for entry in pack.manifest.get("skills", []) or []
        if isinstance(entry, dict)
        for name in [entry.get("name")]
        if isinstance(name, str)
    ]
    dupes = {n for n in manifest_names if manifest_names.count(n) > 1}
    for name in sorted(dupes):
        findings.append(
            Finding(
                "E361",
                SEVERITY_ERROR,
                "manifest.yaml",
                f"manifest lists skill {name!r} more than once",
            )
        )
    return findings


def check_manifest_resolution(pack: SkillPack, *, strict: bool = True) -> list[Finding]:
    """FR-LINT-3: manifest skill entries resolve to real skill dirs."""
    findings: list[Finding] = []
    manifest_names = {
        name
        for entry in pack.manifest.get("skills", []) or []
        if isinstance(entry, dict)
        for name in [entry.get("name")]
        if isinstance(name, str)
    }
    loaded = {skill.name for skill in pack.skills}
    for name in sorted(manifest_names - loaded):
        findings.append(
            Finding(
                "E362",
                SEVERITY_ERROR,
                "manifest.yaml",
                f"manifest lists skill {name!r} but skills/{name}/SKILL.md "
                "does not exist",
            )
        )
    for name in sorted(loaded - manifest_names):
        findings.append(
            Finding(
                "E363",
                SEVERITY_WARNING,
                "manifest.yaml",
                f"skill {name!r} exists on disk but is not declared in the "
                "manifest; it would not be routed knowledge or shipped",
            )
        )
    return findings


def check_knowledge_routing(pack: SkillPack, *, strict: bool = True) -> list[Finding]:
    """FR-LINT-3: knowledge routing entries point at existing files.

    The lint engine loads with ``strict_knowledge=False`` so this check
    reports every routing problem in one pass instead of the loader
    stopping at the first one.
    """
    findings: list[Finding] = []
    entries = pack.manifest.get("skills", []) or []
    for entry in entries:
        if not isinstance(entry, dict):
            continue
        skill_name = entry.get("name", "<unnamed>")
        for rel in entry.get("knowledge", []) or []:
            rel_str = str(rel)
            if (
                Path(rel_str).is_absolute()
                or ".." in Path(rel_str).parts
                or not rel_str.startswith("knowledge/")
            ):
                findings.append(
                    Finding(
                        "E371",
                        SEVERITY_ERROR,
                        "manifest.yaml",
                        f"skill {skill_name!r} routes knowledge entry "
                        f"{rel_str!r} outside the knowledge/ tree",
                    )
                )
                continue
            target = pack.pack_dir.joinpath(*Path(rel_str).parts)
            if not target.is_file():
                findings.append(
                    Finding(
                        "E370",
                        SEVERITY_ERROR,
                        "manifest.yaml",
                        f"skill {skill_name!r} routes missing knowledge file "
                        f"{rel_str!r}",
                    )
                )
    return findings


# ------------------------------------------------------------- registry
#: Check registry (SDS listing 5): add a check here plus a test, nothing
#: else. Every check shares the uniform signature ``(pack, *, strict)`` so
#: the registry is callable without special cases; only ``frontmatter``
#: consumes ``strict`` today.
CHECKS: dict[str, Callable[..., list[Finding]]] = {
    "structure": check_structure,
    "frontmatter": check_frontmatter,
    "body-sections": check_body_sections,
    "one-level-refs": check_one_level_refs,
    "scripts-executable": check_scripts_executable,
    "bundle-size": check_bundle_size,
    "placeholders": check_placeholders,
    "secrets": check_secrets,
    "unique-names": check_unique_names,
    "manifest-resolution": check_manifest_resolution,
    "knowledge-routing": check_knowledge_routing,
}


def run_lint(pack: SkillPack, *, strict: bool = True) -> list[Finding]:
    """Run every registered check and return sorted findings.

    The result order is deterministic (file, code, line) so CI diffs and
    the JSON output stay stable across runs (FR-LINT-5).
    """
    findings: list[Finding] = []
    for check in CHECKS.values():
        findings.extend(check(pack, strict=strict))
    findings.sort(key=lambda f: (f.file, f.code, f.line or 0, f.detail))
    return findings


def has_errors(findings: Iterable[Finding]) -> bool:
    return any(f.is_error for f in findings)
