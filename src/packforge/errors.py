# -*- coding: utf-8 -*-
"""Stable error codes for the packforge toolchain (SDS chapter 8).

Code ranges by originator:
    E0xx  shared / argument errors
    E1xx  loader (loader.py)
    E2xx  schema validator (schema.py)
    E3xx  lint engine (module M2, reserved)
    E4xx  test harness (module M3, reserved)
    E5xx  exporters (module M4, reserved)
    E6xx  packaging (module M5, reserved)
"""
from __future__ import annotations


class PackforgeError(Exception):
    """Base class for every toolchain error with a stable code."""

    code: str = "E000"

    def __init__(self, detail: str, *, code: str | None = None,
                 file: str | None = None) -> None:
        super().__init__(detail)
        if code is not None:
            self.code = code
        self.detail = detail
        self.file = file

    def to_dict(self) -> dict:
        """Machine-readable form used by the JSON output contract."""
        return {"code": self.code, "file": self.file, "detail": self.detail}


class LoaderError(PackforgeError):
    """Raised by loader.py; codes E101-E109 (SDS listing 4)."""

    code = "E100"


class ValidationError(PackforgeError):
    """One schema violation; produced (not raised) by schema.py, codes E2xx."""

    code = "E200"


class HarnessError(PackforgeError):
    """Raised by the test harness (M3); codes E4xx (SDS listing 3)."""

    code = "E400"
