"""packforge - the AI Act Kit toolchain.

Stages: load (model/loader), validate (schema + later lint), test,
export (platforms), package. Module M1 delivers the core foundations:
the canonical data model, the SKILL.md frontmatter parser and the
schema validator. Later modules build on these interfaces only.
"""

__version__ = "0.1.0"
M1_SCOPE = "model, loader, schema"
