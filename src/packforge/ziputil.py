"""Deterministic ZIP writing (FR-PACK-2 reproducibility, used from M4).

Identical inputs must produce identical archives: sorted enumeration,
a fixed timestamp, fixed compression and preserved unix permission
bits. The ZIP epoch starts at 1980-01-01, which is the canonical fixed
choice (same as SOURCE_DATE_EPOCH conventions).
"""

from __future__ import annotations

import zipfile
from pathlib import Path

FIXED_TIMESTAMP = (1980, 1, 1, 0, 0, 0)
COMPRESS_LEVEL = 6

#: files never shipped inside an archive
EXCLUDED_NAMES = {"__pycache__", ".DS_Store", "*.pyc", ".pytest_cache", ".mypy_cache"}


def _is_excluded(name: str) -> bool:
    from fnmatch import fnmatch

    return any(fnmatch(name, pattern) for pattern in EXCLUDED_NAMES)


def iter_files(root: Path) -> tuple[Path, ...]:
    """Deterministic file enumeration: sorted, exclusion-filtered."""
    collected: list[Path] = []
    for path in root.rglob("*"):
        if not path.is_file():
            continue
        parts = path.relative_to(root).parts
        if any(_is_excluded(part) for part in parts):
            continue
        collected.append(path)
    return tuple(sorted(collected, key=lambda p: p.relative_to(root).as_posix()))


def _canonical_mode(path: Path) -> int:
    """Canonical entry mode: 0o755 when executable, else 0o644.

    Baking the raw local file mode in would make the archive bytes depend
    on the builder's umask or stray chmods (reproducible-builds
    practice: canonicalise permissions). The exec bit itself is
    meaningful (scripts must stay runnable after extraction) and is
    what git tracks, so it is the only bit preserved.
    """
    return 0o755 if path.stat().st_mode & 0o111 else 0o644


def write_zip(zip_path: Path, base_dir: Path, *, arc_prefix: str | None = None) -> Path:
    """Write a deterministic ZIP of everything under ``base_dir``.

    Args:
        zip_path: destination .zip file (parents created).
        base_dir: directory whose contents are archived.
        arc_prefix: optional prefix for every entry, e.g. ``<skill>/``
            so the archive root is the skill folder (FR-EXPORT-1).
    """
    zip_path.parent.mkdir(parents=True, exist_ok=True)
    prefix = arc_prefix.rstrip("/") + "/" if arc_prefix else ""
    with zipfile.ZipFile(
        zip_path, "w", zipfile.ZIP_DEFLATED, compresslevel=COMPRESS_LEVEL
    ) as zf:
        for path in iter_files(base_dir):
            rel = path.relative_to(base_dir).as_posix()
            arcname = f"{prefix}{rel}"
            info = zipfile.ZipInfo(arcname, date_time=FIXED_TIMESTAMP)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = _canonical_mode(path) << 16
            zf.writestr(info, path.read_bytes())
    return zip_path


def iter_zip_names(zip_path: Path) -> tuple[str, ...]:
    """Sorted entry names, for tests asserting archive contents."""
    with zipfile.ZipFile(zip_path) as zf:
        return tuple(sorted(zf.namelist()))
