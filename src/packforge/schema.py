"""Frontmatter schema validator (SRS FR-CORE-3, FR-CORE-4; SDS table 2).

Encodes the Agent Skills portable subset rules as one function returning
``ValidationError`` objects with stable E2xx codes. Collecting all
violations per call is required by FR-CORE-4: one run reports every
problem, not the first one.
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from typing import Any

from .errors import ValidationError
from .model import Skill, SkillPack

REQUIRED_FIELDS = ("name", "description")

#: The portable subset accepted by every target platform (SDS table 2).
PORTABLE_FIELDS = (
    "name",
    "description",
    "license",
    "compatibility",
    "metadata",
    "allowed-tools",
)

NAME_MAX = 64
NAME_PATTERN = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
DESCRIPTION_MAX = 1024
COMPATIBILITY_MAX = 500


def validate_frontmatter(
    frontmatter: Mapping[str, Any], *, dir_name: str | None = None, strict: bool = True
) -> list[ValidationError]:
    """Validate one parsed frontmatter mapping.

    Args:
        frontmatter: the parsed YAML mapping from the loader.
        dir_name: the skill's directory name; when given, ``name`` must
            equal it (FR-CORE-3).
        strict: reject unknown top-level keys (FR-CORE-4), mirroring the
            claude.ai / API upload behaviour.

    Returns:
        All violations found; empty list means the mapping is valid.
    """
    findings: list[ValidationError] = []

    def err(detail: str, code: str) -> None:
        findings.append(ValidationError(detail, code=code))

    if not isinstance(frontmatter, Mapping):
        err("frontmatter must be a mapping of fields", code="E201")
        return findings

    # --- required fields (E201) --------------------------------------
    for required in REQUIRED_FIELDS:
        if required not in frontmatter:
            err(f"missing required field: {required!r}", code="E201")
        elif frontmatter[required] is None:
            err(f"required field is null: {required!r}", code="E201")

    # --- unknown keys, strict mode (E208) -----------------------------
    if strict:
        for key in frontmatter:
            if key not in PORTABLE_FIELDS:
                err(
                    f"unknown field not allowed in strict mode: {key!r} "
                    f"(portable fields are: {', '.join(PORTABLE_FIELDS)})",
                    code="E208",
                )

    # --- name rules (E202, E203, E204) ---------------------------------
    name = frontmatter.get("name")
    if isinstance(name, str) and name:
        if not (1 <= len(name) <= NAME_MAX):
            err(f"name must be 1-{NAME_MAX} characters, got {len(name)}", code="E202")
        if not NAME_PATTERN.match(name):
            err(
                f"name must be lowercase alphanumerics and single hyphens: {name!r}",
                code="E203",
            )
        if dir_name is not None and name != dir_name:
            err(
                f"name {name!r} must equal the parent directory name {dir_name!r}",
                code="E204",
            )
    elif "name" in frontmatter and not isinstance(name, str):
        err("name must be a string", code="E209")

    # --- description rules (E205) ---------------------------------------
    description = frontmatter.get("description")
    if isinstance(description, str):
        if not (1 <= len(description) <= DESCRIPTION_MAX):
            err(
                f"description must be 1-{DESCRIPTION_MAX} characters, "
                f"got {len(description)}",
                code="E205",
            )
    elif "description" in frontmatter:
        err("description must be a string", code="E209")

    # --- compatibility rules (E206) --------------------------------------
    compatibility = frontmatter.get("compatibility")
    if compatibility is not None:
        if not isinstance(compatibility, str):
            err("compatibility must be a string", code="E209")
        elif len(compatibility) > COMPATIBILITY_MAX:
            err(
                f"compatibility must be at most {COMPATIBILITY_MAX} "
                f"characters, got {len(compatibility)}",
                code="E206",
            )

    # --- license / allowed-tools must be strings when present (E209) ----
    for key in ("license", "allowed-tools"):
        value = frontmatter.get(key)
        if value is not None and not isinstance(value, str):
            err(f"{key} must be a string", code="E209")

    # --- metadata must be a string-to-string map (E207) ------------------
    metadata = frontmatter.get("metadata")
    if metadata is not None:
        if not isinstance(metadata, Mapping):
            err(
                "metadata must be a mapping of string keys to string values",
                code="E207",
            )
        else:
            for key, value in metadata.items():
                if not isinstance(key, str) or not isinstance(value, str):
                    err(
                        f"metadata entries must be string-to-string; "
                        f"offending entry: {key!r}: {value!r}",
                        code="E207",
                    )

    return findings


def validate_skill(skill: Skill, *, strict: bool = True) -> list[ValidationError]:
    """Validate a loaded :class:`packforge.model.Skill` against the schema."""
    return validate_frontmatter(
        skill.frontmatter,
        dir_name=skill.path.name,
        strict=strict,
    )


def validate_pack(pack: SkillPack, *, strict: bool = True) -> list[ValidationError]:
    """Validate every skill in a :class:`packforge.model.SkillPack`."""
    findings: list[ValidationError] = []
    for skill in pack.skills:
        for finding in validate_skill(skill, strict=strict):
            finding.file = str(skill.skill_md)
            findings.append(finding)
    return findings
