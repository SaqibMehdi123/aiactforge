"""Loader: SKILL.md frontmatter parser and pack discovery
(FR-CORE-2, FR-CORE-5, FR-CORE-6).

Guarantees:
    * YAML is parsed with ``yaml.safe_load`` only (FR-CORE-2).
    * CRLF and LF line endings are both accepted.
    * The Markdown body is returned verbatim (no trailing normalisation).
    * File references resolve through :func:`safe_resolve`, which rejects
      parent-directory segments and absolute paths (FR-CORE-6).
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

from .errors import LoaderError
from .model import KnowledgeFile, Skill, SkillPack

SKILL_FILE = "SKILL.md"
MANIFEST_FILE = "manifest.yaml"


# ----------------------------------------------------------------- helpers
def safe_resolve(base: Path, relative: str) -> Path:
    """Resolve ``relative`` under ``base`` or raise ``E106`` (path traversal).

    Rejects absolute paths and any component equal to ``..``; this is the
    single chokepoint used by every later resolution (FR-CORE-6).
    """
    rel = str(relative)
    if not rel:
        raise LoaderError("empty reference", code="E106")
    candidate = Path(rel)
    if candidate.is_absolute():
        raise LoaderError(f"absolute path not allowed: {rel!r}", code="E106")
    parts = candidate.parts
    if any(part == ".." for part in parts):
        raise LoaderError(f"path traversal not allowed: {rel!r}", code="E106")
    resolved = base.joinpath(*parts)
    return resolved


def _read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raise LoaderError(
            f"cannot read {path}: {exc}", code="E107", file=str(path)
        ) from None


def _split_frontmatter(text: str, source: str) -> tuple[dict[str, Any], str]:
    """Core parser shared by :func:`split_frontmatter` and the loaders."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        raise LoaderError(
            "SKILL.md must start with a '---' frontmatter delimiter",
            code="E102",
            file=source,
        )
    end = None
    for idx in range(1, len(lines)):
        if lines[idx].strip() == "---":
            end = idx
            break
    if end is None:
        raise LoaderError(
            "frontmatter block is never closed by a second '---'",
            code="E102",
            file=source,
        )
    block = "\n".join(lines[1:end])
    body = "\n".join(lines[end + 1 :])
    if text.endswith("\n"):
        body += "\n"
    try:
        parsed = yaml.safe_load(block)
    except yaml.YAMLError as exc:
        raise LoaderError(
            f"malformed YAML frontmatter: {exc}", code="E101", file=source
        ) from None
    if parsed is None:
        parsed = {}
    if not isinstance(parsed, dict):
        raise LoaderError(
            "frontmatter must be a YAML mapping of fields", code="E101", file=source
        )
    return parsed, body


# ------------------------------------------------------------------ public
def split_frontmatter(text: str) -> tuple[dict[str, Any], str]:
    """Split a SKILL.md document into (frontmatter mapping, body).

    Raises:
        LoaderError: ``E101`` (bad YAML / non-mapping) or ``E102``
            (missing or unterminated ``---`` delimiters).
    """
    return _split_frontmatter(text, "<text>")


def _list_dir_files(path: Path) -> tuple[Path, ...]:
    if not path.is_dir():
        return ()
    return tuple(sorted(p for p in path.iterdir() if p.is_file()))


def load_skill_dir(path: Path) -> Skill:
    """Load one skill directory (``path/SKILL.md`` plus bundled folders).

    Raises:
        LoaderError: ``E108`` when SKILL.md is missing, plus the codes of
            :func:`split_frontmatter` for parse failures.
    """
    path = Path(path)
    skill_md = path / SKILL_FILE
    if not skill_md.is_file():
        raise LoaderError(
            f"{SKILL_FILE} not found in {path}", code="E108", file=str(path)
        )
    frontmatter, body = _split_frontmatter(_read_text(skill_md), str(skill_md))
    name = frontmatter.get("name", "")
    return Skill(
        name=str(name) if name is not None else "",
        path=path,
        frontmatter=frontmatter,
        body=body,
        scripts=_list_dir_files(path / "scripts"),
        references=_list_dir_files(path / "references"),
        assets=_list_dir_files(path / "assets"),
    )


def load_pack(pack_dir: Path, *, strict_knowledge: bool = True) -> SkillPack:
    """Load a canonical pack rooted at ``pack_dir`` (FR-CORE-5).

    Reads ``manifest.yaml``, discovers every ``skills/*/SKILL.md`` and
    every file under ``knowledge/``. Manifest knowledge-routing entries
    are resolved through :func:`safe_resolve` so a hostile manifest can
    never point outside the pack (FR-CORE-6).

    Args:
        strict_knowledge: when True (default), a routed knowledge file
            that does not exist raises ``E105`` at load time. When False,
            the existence check is deferred: the lint engine (M2) loads
            with this flag so one run reports every finding instead of
            stopping at the first missing file (FR-LINT-3). Path
            traversal (``E106``) still raises in both modes.

    Raises:
        LoaderError: ``E103`` manifest missing, ``E104`` manifest invalid,
            ``E105`` routed knowledge file missing (strict mode only),
            ``E106`` traversal.
    """
    pack_dir = Path(pack_dir)
    manifest_path = pack_dir / MANIFEST_FILE
    if not manifest_path.is_file():
        raise LoaderError(
            f"{MANIFEST_FILE} not found in {pack_dir}", code="E103", file=str(pack_dir)
        )
    try:
        manifest = yaml.safe_load(_read_text(manifest_path))
    except yaml.YAMLError as exc:
        raise LoaderError(
            f"malformed manifest.yaml: {exc}", code="E104", file=str(manifest_path)
        ) from None
    if not isinstance(manifest, dict):
        raise LoaderError(
            "manifest.yaml must be a YAML mapping", code="E104", file=str(manifest_path)
        )

    skills_dir = pack_dir / "skills"
    skills: list[Skill] = []
    if skills_dir.is_dir():
        for child in sorted(skills_dir.iterdir()):
            if child.is_dir() and (child / SKILL_FILE).is_file():
                skills.append(load_skill_dir(child))

    knowledge_dir = pack_dir / "knowledge"
    knowledge: list[KnowledgeFile] = []
    if knowledge_dir.is_dir():
        knowledge = [
            KnowledgeFile(p) for p in sorted(knowledge_dir.rglob("*")) if p.is_file()
        ]

    # Resolve manifest knowledge routing through safe_resolve (E106 on
    # traversal in every mode); the existence check (E105) only raises
    # in strict mode so the lint engine can report it as a finding.
    for entry in manifest.get("skills", []) or []:
        if not isinstance(entry, dict):
            continue
        for rel in entry.get("knowledge", []) or []:
            resolved = safe_resolve(pack_dir, str(rel))
            if strict_knowledge and not resolved.is_file():
                raise LoaderError(
                    f"manifest routes missing knowledge file: {rel!r}",
                    code="E105",
                    file=str(manifest_path),
                )

    return SkillPack(
        pack_dir=pack_dir,
        manifest=manifest,
        skills=tuple(skills),
        knowledge=tuple(knowledge),
    )
