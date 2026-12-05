# packforge / ai-act-kit

[![CI](https://github.com/SaqibMehdi123/aiactforge/actions/workflows/ci.yml/badge.svg)](https://github.com/SaqibMehdi123/aiactforge/actions/workflows/ci.yml)
[![Python](https://img.shields.io/badge/python-3.10%20%7C%203.12%20%7C%203.13-blue)](https://www.python.org/)
[![Code style: ruff](https://img.shields.io/badge/code%20style-ruff-261230?logo=ruff)](https://docs.astral.sh/ruff/)
[![Typed: mypy strict](https://img.shields.io/badge/typed-mypy%20strict-blue)](https://mypy.readthedocs.io/)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)
[![Coverage gate](https://img.shields.io/badge/coverage-%E2%89%A585%25%20gate-brightgreen)](pyproject.toml)

**AI Act Kit** is a premium, maintained vertical skill pack for EU AI Act
compliance readiness: ten interlocked skills plus a fact-checked,
post-Digital-Omnibus knowledge base. **packforge** is its Python
toolchain: it validates, tests, compiles and packages the pack for four
agent platforms (Anthropic Agent Skills / Claude, skills.sh,
OpenClaw/ClawHub, Cursor).

Specifications: `AI_Act_Kit_SRS_v1.0.pdf` and `AI_Act_Kit_SDS_v1.0.pdf`.

## Status - all modules M1-M7 delivered

| Module | Scope | Status |
|--------|-------|--------|
| M1 | canonical model, loader, schema validator, fixtures, tests | delivered |
| M2 | lint engine (11 checks, E3xx codes) + full CLI | delivered |
| M3 | test harness: closed test grammar + script sandbox | delivered |
| M4 | platform exporters (claude, skills-sh, clawhub, cursor) | delivered |
| M5 | packaging (deterministic zips, checksums, verify matrix) | delivered |
| M6 | the ten AI Act skills + knowledge base | delivered |
| M7 | CI workflow, scaffold helper, install guides | delivered |

Every module shipped with unit and integration tests; the full suite
(277 toolchain tests + the pack's own 30 checks) runs green. CI gates:
ruff lint/format, strict mypy, an 85 percent coverage floor, and the
byte-reproducibility of every released artifact.

## Install (development)

```bash
cd ai-act-kit
pip install -e ".[dev]"
```

All four gates that CI enforces (see [CONTRIBUTING.md](CONTRIBUTING.md)):

```bash
ruff check src tests && ruff format --check src tests
mypy                       # strict, src/packforge
pytest --cov=packforge --cov-fail-under=85
```

Optional git hooks running the lint gates on every commit:
`pre-commit install` (see `.pre-commit-config.yaml`).

## The command line

```bash
packforge lint   --pack-dir pack            # every check, stable codes
packforge test   --pack-dir pack            # the pack's own suites, sandboxed
packforge build  --pack-dir pack --target all --out dist
packforge package --pack-dir pack --out dist     # refuses if lint/tests fail
packforge verify --pack-dir pack --models claude-sonnet,gpt,gemini
packforge init   --pack-dir new-pack --name my-pack   # scaffold a new pack
```

Exit codes are uniform (SDS table 4): `0` clean/pass, `1` findings or
failures, `2` operational error. Every command supports `--json` for
CI consumption; findings carry stable codes (`E1xx` loader, `E2xx`
schema, `E3xx` lint, `E4xx` harness, `E5xx` exporters, `E6xx`
packaging).

## The pack

`pack/` holds the product: ten skills under `skills/ai-act-*` (inventory,
Article 5 ban screen, risk classifier, obligation mapper, Annex IV
documentation, logging/transparency, conformity route, FRIA, GPAI
evidence, deadline navigator), the shared knowledge base under
`knowledge/`, and each skill's own test file under `tests/`. The
manifest routes shared knowledge into each skill's `references/` at
build time, so every exported skill is self-contained.

The knowledge base reflects the AI Act as amended by Regulation (EU)
2026/1744 (the Digital Omnibus on AI, adopted 8 July 2026): Annex III
high-risk obligations on 2 December 2027, Annex I product-embedded
systems on 2 August 2028, Article 50 transparency already in force,
and the new Article 5 prohibitions from 2 December 2026.

## Distribution

`packforge build` compiles the pack four ways under `dist/`:

- `dist/claude/` - skill folders plus per-skill ZIPs whose root is the
  skill folder (claude.ai upload), with the install guide covering
  Claude Code personal and project paths;
- `dist/skills-sh/` - repository-shaped tree with `skills.sh.json` and
  the README for `npx skills add`;
- `dist/clawhub/` - the MIT-0 free subset (ban-check and
  deadline-navigator) with skill cards and publish hints;
- `dist/cursor/` - `.cursor/rules/*.mdc` rules plus native copies in
  `.cursor/skills/` and `.agents/skills/`.

`packforge package` seals the four trees into ZIP archives with
SHA-256 checksums, a machine-readable `manifest.json` (versions,
targets, model-compatibility matrix) and a changelog entry derived
from conventional commits. Builds are byte-reproducible: identical
inputs produce identical checksums.

## Licensing

The toolchain is MIT-licensed (see LICENSE). The AI Act Kit pack content
is proprietary: evaluation and personal use are free, and the ClawHub
distribution subset ships as MIT-0 per that registry's terms; commercial
deployment, redistribution and resale require a purchased license (see
[LICENSE-CONTENT.md](LICENSE-CONTENT.md)).

## Supply chain

Every workflow pins its GitHub Actions to immutable commit SHAs
(kept current by Dependabot), releases carry SLSA build-provenance
attestations, and CI continuously runs gitleaks secret scanning,
CodeQL static analysis and dependency review
([security.yml](.github/workflows/security.yml)).

AI Act Kit is decision-support tooling: it structures compliance work and
its outputs are drafts for professional review, not legal advice.
