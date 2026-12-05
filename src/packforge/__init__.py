"""packforge - the AI Act Kit toolchain.

Stages: load (model/loader), validate (schema + lint), test (testing +
sandbox), export (platforms), package (packaging/verify), scaffold
(scaffold). Modules M1-M7 are delivered; each stage consumes the
interfaces of the previous one only.

The version is single-sourced from the installed distribution metadata
(``pyproject.toml`` is the only place it is written); the fallback keeps
imports working from an uninstalled source tree.
"""

from __future__ import annotations

from importlib.metadata import PackageNotFoundError, version

__all__ = ["__version__"]

try:
    __version__ = version("packforge")
except PackageNotFoundError:  # pragma: no cover - uninstalled source tree
    __version__ = "1.0.0"
