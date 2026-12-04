# -*- coding: utf-8 -*-
"""Shared helpers: build synthetic canonical packs in tmp_path.

Used by the lint, testing, exporter and packaging unit tests so every
check is pinned to a minimal reproducible pack, per the SDS testing
chapter ("one test per registered check, both polarities").
"""
from __future__ import annotations

from pathlib import Path
from typing import Dict, Iterable, List, Optional

import yaml

VALID_SKILL_FM = {
    "name": "sample-skill",
    "description": "A canonical sample skill used by packforge unit tests.",
    "license": "MIT",
}

VALID_MANIFEST = {
    "pack": "sample",
    "version": "0.1.0",
    "license": "MIT",
    "targets": ["claude", "skills-sh", "clawhub", "cursor"],
    "skills": [{"name": "sample-skill", "version": "0.1.0"}],
}

CANONICAL_SECTIONS = """## Overview
Sample overview.

## When to use this skill
During packforge tests only.

## Instructions
Follow the canonical shape.

## Output
No output.
"""


def write_skill(pack_root: Path, name: str, *,
                frontmatter: Optional[Dict] = None,
                body: Optional[str] = None,
                scripts: Iterable[str] = (),
                references: Iterable[str] = (),
                assets: Iterable[str] = ()) -> Path:
    """Write ``skills/<name>/SKILL.md`` plus optional bundle files.

    Args:
        frontmatter: mapping written as YAML; defaults to a valid
            six-field subset with the correct name.
        body: markdown body; defaults to the canonical section shape.
        scripts: file names (with content as the string value when the
            item is a tuple ``(name, content)``) under scripts/.
        references: same contract under references/.
        assets: same contract under assets/.
    """
    skill_dir = pack_root / "skills" / name
    skill_dir.mkdir(parents=True, exist_ok=True)
    if frontmatter is None:
        fm = {"name": name, "description": VALID_SKILL_FM["description"],
              "license": "MIT"}
    else:
        fm = dict(frontmatter)
        fm.setdefault("name", name)
    doc = "---\n" + yaml.safe_dump(fm, sort_keys=False) + "---\n\n"
    doc += body if body is not None else CANONICAL_SECTIONS
    (skill_dir / "SKILL.md").write_text(doc, encoding="utf-8")

    def _files(sub: str, items: Iterable) -> None:
        target = skill_dir / sub
        for item in items:
            if isinstance(item, tuple):
                filename, content = item
            else:
                filename, content = item, f"{item} content\n"
            target.mkdir(parents=True, exist_ok=True)
            (target / filename).write_text(content, encoding="utf-8")

    _files("scripts", scripts)
    _files("references", references)
    _files("assets", assets)
    return skill_dir


def make_pack(root: Path, *,
              manifest: Optional[Dict] = None,
              skill_name: str = "sample-skill",
              skill_body: Optional[str] = None,
              knowledge: Iterable[str] = (),
              route_knowledge: Optional[List[str]] = None,
              extra_skills: Iterable[str] = ()) -> Path:
    """Create a valid canonical pack at ``root`` (default: one skill).

    Args:
        manifest: full manifest mapping; default is VALID_MANIFEST with
            the skill entry rewritten to ``skill_name``.
        route_knowledge: knowledge paths appended to the skill entry.
        extra_skills: additional skill names written with valid shape.
    """
    root.mkdir(parents=True, exist_ok=True)
    if manifest is None:
        manifest = yaml.safe_load(yaml.safe_dump(VALID_MANIFEST))
        manifest["skills"] = [
            {"name": skill_name, "version": "0.1.0"}
        ]
    if route_knowledge:
        manifest["skills"][0]["knowledge"] = list(route_knowledge)
    (root / "manifest.yaml").write_text(
        yaml.safe_dump(manifest, sort_keys=False), encoding="utf-8")

    write_skill(root, skill_name, body=skill_body)
    for name in extra_skills:
        write_skill(root, name)

    knowledge_dir = root / "knowledge"
    knowledge_dir.mkdir(exist_ok=True)
    for item in knowledge:
        if isinstance(item, tuple):
            filename, content = item
        else:
            filename, content = item, f"# {item}\nshared knowledge.\n"
        (knowledge_dir / filename).write_text(content, encoding="utf-8")
    return root
