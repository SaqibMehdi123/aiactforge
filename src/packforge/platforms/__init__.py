"""Platform exporters (SRS FR-EXPORT-1..7; SDS chapter 5, module M4).

Each exporter is a function from a validated SkillPack to a written tree
plus an :class:`ExportResult`; the registry below is the complete list
of supported targets (FR-CLI-2). A fifth platform is a new module
under platforms/ plus a registry entry, with no changes upstream.
"""

from __future__ import annotations

import shutil
from collections.abc import Callable
from pathlib import Path

from ..errors import ExportError
from ..model import SkillPack
from ..schema import validate_pack
from .base import ExportContext, ExportResult

#: Exporter signature: (pack, target tree, keyword context) -> result.
Exporter = Callable[..., ExportResult]

#: target name -> exporter function (SDS table 3)
EXPORTERS: dict[str, Exporter] = {}


def _register(name: str) -> Callable[[Exporter], Exporter]:
    def deco(fn: Exporter) -> Exporter:
        EXPORTERS[name] = fn
        return fn

    return deco


@_register("claude")
def _claude(pack: SkillPack, out_dir: Path, *, ctx: ExportContext) -> ExportResult:
    from .claude import export

    return export(pack, out_dir, ctx=ctx)


@_register("skills-sh")
def _skills_sh(pack: SkillPack, out_dir: Path, *, ctx: ExportContext) -> ExportResult:
    from .skills_sh import export

    return export(pack, out_dir, ctx=ctx)


@_register("clawhub")
def _clawhub(pack: SkillPack, out_dir: Path, *, ctx: ExportContext) -> ExportResult:
    from .clawhub import export

    return export(pack, out_dir, ctx=ctx)


@_register("cursor")
def _cursor(pack: SkillPack, out_dir: Path, *, ctx: ExportContext) -> ExportResult:
    from .cursor import export

    return export(pack, out_dir, ctx=ctx)


ALL_TARGETS: tuple[str, ...] = ("claude", "skills-sh", "clawhub", "cursor")


class BuildOutcome:
    """Aggregate of one build run (FR-CLI-2 ``--target`` values)."""

    def __init__(
        self, results: tuple[ExportResult, ...], violations: tuple[str, ...] = ()
    ) -> None:
        self.results = results
        self.violations = violations

    @property
    def ok(self) -> bool:
        return not self.violations and all(r.ok for r in self.results)

    def to_json(self) -> dict[str, object]:
        return {
            "ok": self.ok,
            "violations": list(self.violations),
            "results": [r.to_json() for r in self.results],
        }


def build_targets(pack: SkillPack, target: str, out_dir: Path) -> BuildOutcome:
    """Build one or all targets for ``pack`` under ``out_dir``.

    Pre-validates the source pack (E500 refusal) so an invalid pack is
    never exported, then runs each exporter and returns its outcome;
    per-target output lives under ``out_dir/<target>/``.
    """
    findings = validate_pack(pack, strict=True)
    if findings:
        raise ExportError(
            "pack has schema violations; export refused: "
            + "; ".join(f"{f.code}: {f.detail}" for f in findings[:5]),
            code="E500",
        )

    names = list(ALL_TARGETS) if target == "all" else [target]
    if target not in ALL_TARGETS and target != "all":
        raise ExportError(f"unknown target {target!r}", code="E500")

    ctx = ExportContext.from_manifest(pack.manifest)
    results: list[ExportResult] = []
    for name in names:
        target_dir = Path(out_dir) / name
        if target_dir.exists():
            # the exporter owns its target tree: a stale tree must not
            # leak into the new build (idempotent re-builds)
            shutil.rmtree(target_dir)
        results.append(EXPORTERS[name](pack, target_dir, ctx=ctx))
    return BuildOutcome(tuple(results))


__all__ = [
    "ALL_TARGETS",
    "EXPORTERS",
    "BuildOutcome",
    "ExportContext",
    "ExportResult",
    "build_targets",
]
