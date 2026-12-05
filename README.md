<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/emblem-dark.svg">
    <img src="assets/emblem-light.svg" alt="AI Act Kit emblem — shield and ring of twelve stars" width="160">
  </picture>
</p>

<h1 align="center">AI Act Kit</h1>

<p align="center"><strong>Ten interlocked agent skills for EU AI Act compliance readiness,<br>fact-checked, sandbox-tested and packaged for four platforms.</strong></p>

<p align="center">
  <a href="https://github.com/SaqibMehdi123/aiactforge/actions/workflows/ci.yml"><img src="https://github.com/SaqibMehdi123/aiactforge/actions/workflows/ci.yml/badge.svg" alt="CI status"></a>
  <a href="https://github.com/SaqibMehdi123/aiactforge/releases/tag/v1.0.0"><img src="https://img.shields.io/github/v/release/SaqibMehdi123/aiactforge" alt="Release v1.0.0"></a>
  <img src="https://img.shields.io/badge/python-3.10%20%E2%80%93%203.13-3776AB?logo=python&logoColor=white" alt="Python 3.10–3.13">
  <a href="https://docs.astral.sh/ruff/"><img src="https://img.shields.io/badge/code%20style-ruff-261230?logo=ruff" alt="Code style: ruff"></a>
  <a href="https://mypy.readthedocs.io/"><img src="https://img.shields.io/badge/typed-mypy%20strict-blue" alt="Typed: mypy strict"></a>
  <a href="pyproject.toml"><img src="https://img.shields.io/badge/coverage-%E2%89%A585%25%20gate-brightgreen" alt="Coverage gate 85%"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-green" alt="License: MIT"></a>
</p>

AI Act Kit gives compliance, product and engineering teams a working EU AI Act
program inside the agents they already use: a systems register, a risk
classifier, an obligation matrix, documentation drafts and a deadline
navigator — all driven by a fact-checked knowledge base that reflects the AI
Act as amended by the Digital Omnibus (Regulation (EU) 2026/1744).
**packforge**, the toolchain in this repository, is what keeps the kit
honest: it lints every skill, sandbox-tests its scripts, compiles the pack
for Claude, skills.sh, ClawHub and Cursor, and seals byte-reproducible
archives with SHA-256 checksums.

## Contents

- [Why this kit exists](#why-this-kit-exists)
- [What is inside the pack](#what-is-inside-the-pack)
  - [The ten skills](#the-ten-skills)
  - [The knowledge base](#the-knowledge-base)
- [Getting the pack](#getting-the-pack)
- [Installing on each platform](#installing-on-each-platform)
- [The packforge CLI](#the-packforge-cli)
- [Quality gates](#quality-gates)
- [Security and supply chain](#security-and-supply-chain)
- [Project layout](#project-layout)
- [Roadmap](#roadmap)
- [Contributing](#contributing)
- [License](#license)
- [Support](#support)

## Why this kit exists

The AI Act's calendar is unforgiving and the text keeps moving: the Article 5
prohibitions apply from 2 December 2026, most Annex III high-risk
obligations from 2 December 2027, and product-embedded systems from
2 August 2028 — all as rescheduled by the Digital Omnibus. Teams track
this in scattered spreadsheets and stale PDF checklists.

Agents such as Claude and Cursor can do this drafting work well, but only
when the instructions they receive are structured, current and verifiable.
Generic prompts fail on all three. AI Act Kit fills that gap: one
maintained skill pack with a fact-checked knowledge base, per-skill
sandboxed tests, deterministic helpers, and quality gates that run in CI —
packaged for the four platforms agents already live in.

## What is inside the pack

### The ten skills

The skills interlock: `ai-act-inventory` is the entry point and produces
the register that every other skill consumes.

| Skill | What it does |
| --- | --- |
| `ai-act-inventory` | Builds the organisation-wide AI systems register (system, role, data, lifecycle fields) and the gap list every other skill consumes |
| `ai-act-ban-check` | Screens practices against the Article 5 prohibited-use list with a defensible per-practice verdict trail |
| `ai-act-risk-classifier` | Classifies each system as prohibited, high-risk (Article 6 / Annex III), transparency-only or minimal — with a citable rationale |
| `ai-act-obligation-mapper` | Maps obligations per actor role (provider, deployer, importer, distributor) into an assignable matrix with owners and due dates |
| `ai-act-technical-docs` | Drafts Annex IV technical documentation skeletons with per-section completion checklists (kept ten years, Article 11) |
| `ai-act-logging-transparency` | Designs Article 12 event-log schemas for high-risk systems and Article 50 transparency measures including synthetic-content marking |
| `ai-act-conformity-route` | Determines the Article 43 conformity assessment route, CE marking and registration steps, and drafts the Article 47 declaration plan |
| `ai-act-fria` | Drafts the Article 27 fundamental rights impact assessment with the affected-groups analysis its six required elements demand |
| `ai-act-gpai` | Assesses Articles 53–55 GPAI obligations and produces the evidence request a downstream builder sends to the model provider |
| `ai-act-deadline-navigator` | Tracks obligations against the official application dates (2025–2028) and produces a readiness gap report with a dated score |

Each skill ships with deterministic Python helpers under `scripts/` and its
own test file; `packforge test` runs all thirty checks in a sandbox before
anything is packaged.

### The knowledge base

The pack's thirteen knowledge files live in `pack/knowledge/` and are routed
into each skill's `references/` at build time, so every exported skill is
self-contained. All facts were verified against the post-Digital-Omnibus
text (Regulation (EU) 2024/1689 as amended by Regulation (EU) 2026/1744,
adopted 8 July 2026).

<details>
<summary>The thirteen knowledge files</summary>

| File | Covers |
| --- | --- |
| `article-digest.md` | Article-by-article digest of the consolidated regulation |
| `actor-roles.md` | Provider, deployer, importer and distributor roles |
| `annex-3-domains.md` | Annex III high-risk areas and the Article 6 filters |
| `annex-4-outline.md` | Annex IV technical documentation outline |
| `art5-prohibitions.md` | Article 5 prohibited practices screening card |
| `obligations-matrix.md` | Obligations by actor role and tier |
| `conformity-routes.md` | Article 43 assessment routes and Article 47 declaration |
| `logging-art12.md` | Article 12 logging and record-keeping |
| `transparency-art50.md` | Article 50 transparency obligations |
| `fria-guide.md` | Article 27 fundamental rights impact assessments |
| `gpai-code.md` | Articles 53–55 GPAI obligations and downstream evidence |
| `deadlines-timeline.md` | Application timeline after the Digital Omnibus (verified 2026-12) |
| `penalties-scale.md` | Article 99 penalties scale and enforcement notes |

</details>

## Getting the pack

Download the [v1.0.0 release](https://github.com/SaqibMehdi123/aiactforge/releases/tag/v1.0.0)
assets, then verify them — this is the actual digest set:

```bash
sha256sum -c SHA256SUMS
# claude.zip: OK     (455adb1a11a640fe6e1ddf073bfa8e934593b15c569f7e4f59e89e7923f3ab35)
# skills-sh.zip: OK  (4e40caa432cb6d8ca5dc02c98c303fff009e8aa6702b8c05f0991b98e62dafae)
# clawhub.zip: OK    (3f0f7557efb72368630fde4c49fc99befbd2866fe9a434b5c2cc1b39daab3eb7)
# cursor.zip: OK     (44d90fef49ec6cf1ebea1c03165bb86506059fed8198970f506f84db5990af10)
```

| Asset | Contents |
| --- | --- |
| `claude.zip` | Skill folders plus per-skill ZIPs whose root is the skill folder, for claude.ai upload |
| `skills-sh.zip` | Repository-shaped tree with `skills.sh.json` for `npx skills add` |
| `clawhub.zip` | The MIT-0 free subset (ban-check and deadline-navigator) with skill cards |
| `cursor.zip` | `.cursor/rules/*.mdc` plus native copies in `.cursor/skills/` and `.agents/skills/` |
| `manifest.json` | Machine-readable release manifest: versions, targets, licensing, model-compatibility matrix |
| `SHA256SUMS` | Digests for every sealed artifact |
| `verify-evidence.json` | Verification evidence from `packforge verify` re-running the suites |

Reproducibility is verified, not claimed: cloning this repository and
running `packforge package` rebuilds all four archives with exactly the
published digests — fixed timestamps, canonical entry modes and fixed
compression, so no build metadata ever leaks into the bytes.

## Installing on each platform

### Claude

**Claude Code (personal, all projects)** — copy a skill folder into
`~/.claude/skills/`:

```bash
mkdir -p ~/.claude/skills/ai-act-inventory
cp -R skills/ai-act-inventory/. ~/.claude/skills/ai-act-inventory/
```

**Claude Code (project scoped)** — copy the folder into `.claude/skills/`
inside your repository instead, and check it into version control so the
whole team shares it.

**claude.ai (web)** — Settings → Capabilities → Skills → Upload skill, and
upload `zips/<name>.zip`; each archive's root is the skill folder itself,
exactly as claude.ai expects.

### skills.sh

```bash
npx skills add SaqibMehdi123/aiactforge            # choose skills + agents
npx skills add SaqibMehdi123/aiactforge --skill ai-act-inventory -a claude-code
```

The `skills-sh` export carries `skills.sh.json`; the installer records the
chosen skills in `skills-lock.json`.

### ClawHub

The ClawHub export is the free, MIT-0 subset — `ai-act-ban-check` and
`ai-act-deadline-navigator` — so it can ship under that registry's terms:

```bash
npm i -g clawhub
clawhub login
clawhub publish ai-act-ban-check
```

### Cursor

Copy the three directories into your project root:

```bash
cp -R .cursor/rules/*   <your-project>/.cursor/rules/
cp -R .cursor/skills/*  <your-project>/.cursor/skills/
cp -R .agents/skills/*  <your-project>/.agents/skills/
```

`.cursor/rules/<name>.mdc` gives every agent a description-driven rule;
`.cursor/skills/` and `.agents/skills/` carry the native skill folders.
After extracting a ZIP, re-enable helper scripts with
`chmod +x .cursor/skills/<name>/scripts/*`.

## The packforge CLI

Development install (Python 3.10+):

```bash
git clone https://github.com/SaqibMehdi123/aiactforge.git
cd aiactforge
pip install -e ".[dev]"
```

| Command | Purpose |
| --- | --- |
| `packforge lint --pack-dir pack` | Every check, stable finding codes |
| `packforge test --pack-dir pack` | The pack's own suites, sandboxed |
| `packforge build --pack-dir pack --target all --out dist` | Compile the four platform trees |
| `packforge package --pack-dir pack --out dist` | Seal zips + checksums; refuses if lint or tests fail |
| `packforge verify --pack-dir pack --models claude-sonnet,gpt,gemini` | Re-run suites, update the compatibility matrix |
| `packforge init --pack-dir new-pack --name my-pack` | Scaffold an immediately-valid new pack |

A real packaging run:

```console
$ packforge package --pack-dir pack --out dist
packforge package — dist: dist
  455adb1a11a640fe...  claude.zip (123217 bytes)
  4e40caa432cb6d8c...  skills-sh.zip (64275 bytes)
  3f0f7557efb72368...  clawhub.zip (15708 bytes)
  44d90fef49ec6cf1...  cursor.zip (134385 bytes)
```

Exit codes are uniform: `0` clean/pass, `1` findings or failures, `2`
operational error. Every command supports `--json` for CI consumption.
Finding codes are stable and grouped by module: `E1xx` loader, `E2xx`
schema, `E3xx` lint, `E4xx` harness, `E5xx` exporters, `E6xx` packaging.

<details>
<summary>What the lint engine checks (E3xx)</summary>

Frontmatter presence and well-formedness, name and version formats,
description presence, duplicate detection, reference targets existing,
script executability and sandbox safety, test-file grammar, and
manifest-to-skill consistency — eleven checks with stable codes that CI
and `--json` consumers can branch on.

</details>

## Quality gates

Every push and pull request runs the matrix on GitHub Actions —
Linux and macOS, Python 3.10, 3.12 and 3.13 — and must pass all four
gates:

- **ruff** lint and format check (E, W, F, I, B, C4, UP, SIM, RUF rules);
- **mypy** in strict mode with zero findings, on a typed API (`py.typed`);
- **pytest** with the coverage floor at 85 percent — currently 277
  toolchain tests at 94 percent coverage, plus the pack's own 30
  sandboxed checks;
- **byte-reproducibility** — the packaged archives must rebuild with
  identical digests on every matrix leg.

The toolchain also enforces its own rules on the product: `packforge
package` refuses to write anything when lint or tests fail, and
`packforge verify` re-runs the suites per model and records evidence.

<details>
<summary>Module map (M1–M7, all delivered)</summary>

| Module | Scope |
| --- | --- |
| M1 | Canonical model, loader, schema validator, fixtures, tests |
| M2 | Lint engine (11 checks, E3xx codes) + full CLI |
| M3 | Test harness: closed test grammar + script sandbox |
| M4 | Platform exporters (claude, skills-sh, clawhub, cursor) |
| M5 | Packaging: deterministic zips, checksums, verify matrix |
| M6 | The ten AI Act skills + knowledge base |
| M7 | CI workflow, scaffold helper, install guides |

</details>

## Security and supply chain

- Every GitHub Action is pinned to an immutable commit SHA, kept current
  by Dependabot;
- a dedicated [security workflow](.github/workflows/security.yml) runs
  gitleaks secret scanning, CodeQL static analysis and dependency review;
- released archives carry SLSA build-provenance attestations;
- skill scripts run inside a `unshare`-namespaced sandbox with no network
  and a read-only root during tests;
- vulnerabilities are reported through [SECURITY.md](SECURITY.md).

## Project layout

```
pack/            The product: 10 skills, 13 knowledge files, manifest.yaml
src/packforge/   The toolchain: loader, lint, sandbox, exporters, packaging
tests/           277 toolchain tests (unit, integration, real-pack content)
.github/         CI, security and publish workflows, issue templates
assets/          README emblem (light and dark variants)
```

## Roadmap

- **v1.0.x** — keep the knowledge base current as implementing and
  delegated acts land; extend the model-compatibility matrix;
- **under consideration** — a penalties exposure calculator, human
  oversight (Article 14) worksheets, and PyPI availability of the
  toolchain (the publishing workflow exists and activates when
  `PYPI_PUBLISH` is set).

## Contributing

Contributions are welcome — see [CONTRIBUTING.md](CONTRIBUTING.md) for the
four gates your change must pass and the pre-commit hook that runs them.
Commit subjects follow conventional commits; the release changelog is
generated from them, so the discipline is load-bearing.

## License

Two licenses apply, cleanly separated:

- the **toolchain** (everything under `src/`, `tests/`, workflows) is
  [MIT](LICENSE);
- the **pack content** (everything under `pack/`) is proprietary: free for
  evaluation and personal use, MIT-0 for the ClawHub free subset, and
  commercial deployment, redistribution or resale require a purchased
  license — the full terms are in
  [LICENSE-CONTENT.md](LICENSE-CONTENT.md).

AI Act Kit is decision-support tooling: it structures compliance work and
its outputs are drafts for professional review, not legal advice.

## Support

- Bugs and feature requests: [open an issue](https://github.com/SaqibMehdi123/aiactforge/issues);
- security reports: [SECURITY.md](SECURITY.md);
- release notes: [CHANGELOG.md](CHANGELOG.md).

---

<p align="center">Maintained by <strong>Saqib Mehdi</strong>. If AI Act Kit saves your team a compliance cycle, a star helps others find it.</p>
