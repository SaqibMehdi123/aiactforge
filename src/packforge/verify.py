# -*- coding: utf-8 -*-
"""Verify: re-run suites and update the model matrix (SRS FR-PACK-3; M5).

``packforge verify`` re-runs every skill's test suites and records the
per-model pass results, producing the evidence artefact behind the
update guarantee: a dated JSON evidence file plus an updated
compatibility matrix in ``dist/manifest.json`` when one exists.

Deterministic suite checks are model-independent, so each declared
model records the same suite outcome; the matrix exists so a scheduled
job (FR-CI-3) re-runs verification after provider model updates and the
artefact shows the date and result of the latest run per model.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from .model import SkillPack
from .testing import run_tests


@dataclass(frozen=True)
class VerificationEvidence:
    """Outcome of one verification run (FR-PACK-3)."""

    pack: str
    version: str
    models: Dict[str, Dict[str, object]] = field(default_factory=dict)
    suite: Dict[str, int] = field(default_factory=dict)
    evidence_path: Optional[Path] = None

    @property
    def passed(self) -> bool:
        return not (self.suite.get("failed")
                    or any(row.get("status") == "fail"
                           for row in self.models.values()))

    def to_json(self) -> dict:
        return {"pack": self.pack, "version": self.version,
                "passed": self.passed, "suite": self.suite,
                "models": self.models,
                "evidence": str(self.evidence_path) if self.evidence_path
                            else None}

    def to_text(self) -> str:
        lines = [f"packforge verify — pack: {self.pack} "
                 f"({self.version})",
                 "suite: "
                 f"{self.suite.get('passed', 0)} passed, "
                 f"{self.suite.get('failed', 0)} failed, "
                 f"{self.suite.get('skipped', 0)} skipped"]
        for model in sorted(self.models):
            row = self.models[model]
            lines.append(f"  {model:16s} {row.get('status')} "
                         f"(checked {row.get('checked_at')})")
        if not self.models:
            lines.append("  no models declared; suite-only verification")
        verdict = "verified" if self.passed else "FAILED"
        lines.append(f"result: {verdict}")
        if self.evidence_path:
            lines.append(f"evidence: {self.evidence_path}")
        return "\n".join(lines)


def _default_evidence_path(pack: SkillPack) -> Path:
    return pack.pack_dir.parent / "dist" / "verify-evidence.json"


def verify_pack(pack: SkillPack, models: Optional[List[str]] = None,
               evidence_path: Optional[Path] = None,
               ) -> VerificationEvidence:
    """Re-run all suites and update the model-compatibility matrix.

    Args:
        pack: loaded canonical pack.
        models: explicit model ids; defaults to the manifest's
            ``models`` seed.
        evidence_path: where the evidence artefact is written; defaults
            to ``dist/verify-evidence.json`` next to the pack.

    Returns:
        The :class:`VerificationEvidence` for the run.
    """
    model_ids = list(models) if models else \
        [m for m in (pack.manifest.get("models") or []) if isinstance(m, str)]

    report = run_tests(pack)
    checked_at = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    status = "pass" if report.passed else "fail"
    matrix = {model: {"status": status, "suite": report.summary,
                      "checked_at": checked_at}
              for model in model_ids}

    path = Path(evidence_path) if evidence_path else \
        _default_evidence_path(pack)
    evidence = VerificationEvidence(
        pack=str(pack.manifest.get("pack", "")),
        version=str(pack.manifest.get("version", "")),
        models=matrix, suite=report.summary, evidence_path=path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(evidence.to_json(), indent=2,
                               sort_keys=True) + "\n", encoding="utf-8")

    # update the compatibility matrix inside an existing dist/manifest.json
    manifest_json = path.parent / "manifest.json"
    if manifest_json.is_file():
        try:
            payload = json.loads(manifest_json.read_text(encoding="utf-8"))
            compat = payload.setdefault("compatibility", {})
            for model, row in matrix.items():
                compat[model] = row["status"]
            payload["verified_at"] = checked_at
            manifest_json.write_text(
                json.dumps(payload, indent=2, sort_keys=True) + "\n",
                encoding="utf-8")
        except (OSError, ValueError):
            pass  # malformed dist manifest: evidence file still written
    return evidence
