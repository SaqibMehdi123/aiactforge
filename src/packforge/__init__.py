"""packforge - the AI Act Kit toolchain.

Stages: load (model/loader), validate (schema + lint), test (testing +
sandbox), export (platforms), package (packaging/verify), scaffold
(scaffold). Modules M1-M7 are delivered; each stage consumes the
interfaces of the previous one only.
"""

__version__ = "0.1.0"
SCOPE = "model, loader, schema, lint, testing, sandbox, platforms, packaging, verify, scaffold, cli"
