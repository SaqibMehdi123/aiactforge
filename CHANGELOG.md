# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).
`packforge package` derives the per-release changelog inside `dist/` from
conventional commits, so write commit subjects accordingly.

## [Unreleased]

### Added
- Supply-chain hardening: every GitHub Action pinned to an immutable
  commit SHA with a Dependabot-updatable version comment; a dedicated
  `security.yml` workflow running gitleaks secret scanning, CodeQL
  static analysis and pull-request dependency review; SLSA
  build-provenance attestations attached to released archives
  (`attest-build-provenance` on the tag pipeline).
- Dormant PyPI publishing workflow (`publish.yml`) using OIDC trusted
  publishing; activates only when the repository variable
  `PYPI_PUBLISH` is set to `true`.
- `LICENSE-CONTENT.md`: explicit content license for the pack material
  (free evaluation and personal use; MIT-0 ClawHub subset as marked;
  commercial deployment, redistribution and resale require a purchased
  license).

### Changed
- README: supply-chain and licensing sections link the new content
  license and security workflow.
- README redesigned along professional README practice: centered
  emblem with light and dark variants (`assets/emblem-*.svg`, the
  GitHub `<picture>` prefers-color-scheme pattern), badge row, table
  of contents, the ten skills and thirteen knowledge files as
  scannable tables, per-platform install instructions, a real
  packaging-run transcript with the published digests, collapsible
  secondary material (knowledge files, lint checks, module map), and
  verified quality-gate numbers (277 tests, 94 percent coverage,
  byte-identical rebuild from a fresh clone).

## [1.0.0] - 2026-12-05

### Added
- M1 core: canonical model, `SKILL.md` loader, frontmatter schema
  validator with stable E1xx/E2xx codes (66 tests).
- M2 lint engine: 11 checks with E3xx codes, secrets scan with
  allow-comment escape, full CLI with JSON output and uniform exit
  codes 0/1/2.
- M3 test harness: closed `tests/<skill>.test.yaml` grammar,
  script sandbox (temp HOME, env whitelist, network denial, 30s
  group-kill timeout, output caps).
- M4 platform exporters: Claude (skill folders + upload zips),
  skills.sh (repo layout + `skills.sh.json`), ClawHub (MIT-0 free
  subset + skill cards), Cursor (`.mdc` rules + native copies).
- M5 packaging: lint/test/semver refusal gates, byte-reproducible
  sealed zips with SHA-256 checksums, `manifest.json`,
  `verify-evidence.json`.
- M6 pack content: ten interlocked `ai-act-*` skills plus an
  11-file fact-checked knowledge base reflecting Regulation (EU)
  2026/1744 (Digital Omnibus on AI).
- M7 distribution: GitHub Actions CI (3 OS/Python matrix, 85%
  coverage gate), tag-triggered release packaging, nightly model
  verification, `packforge init` scaffolding.

### Changed
- Toolchain version aligned with the release: packforge 1.0.0
  (single-sourced from installed metadata).
- Engineering hardening: ruff (lint + format) and strict mypy gates
  with zero findings; PEP 639 SPDX license metadata, classifiers,
  package URLs; typed public API (`py.typed`); platform-exporter
  registry fully typed.
- CI hardening: least-privilege permissions, pip caching, lint and
  type-check job, run cancellation, job timeouts, manual dispatch.

### Fixed
- Workflow trigger nesting (`tags` under `push`) and invalid YAML
  in a step name that made GitHub reject the whole workflow file.
- macOS CI: sandbox enforcement tests now use a portable executable
  stub instead of hardcoded `/usr/bin/unshare`.
- Lint duplicate/manifest checks no longer admit `None` skill names.
