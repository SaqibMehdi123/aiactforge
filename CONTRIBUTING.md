# Contributing to aiactforge

Thanks for your interest in improving the AI Act Kit / packforge
toolchain. This repository has a strict quality pipeline; a change that
does not pass every gate below will be rejected by CI, so please run the
same gates locally.

## Development setup

```bash
git clone https://github.com/SaqibMehdi123/aiactforge.git
cd aiactforge
pip install -e ".[dev]"
```

Requires Python 3.10+. The only runtime dependency is PyYAML.

## Before every commit

Run all four gates; each must be clean:

```bash
ruff check src tests            # lint (E,W,F,I,B,C4,UP,SIM,RUF)
ruff format --check src tests   # formatting
mypy                            # strict type-check of src/packforge
pytest --cov=packforge --cov-fail-under=85
```

`ruff format src tests` fixes formatting automatically. The coverage
gate (85%) and strict mypy are enforced in CI, not negotiable locally.

Optional but recommended: install the git hooks so the lint and format
gates run on every commit:

```bash
pip install pre-commit   # if not already in your environment
pre-commit install
```

## Commit messages: conventional format, mandatory

`packforge package` derives the release changelog from conventional
commit subjects, so **every commit subject must follow the format**
`type(scope): summary` with types like `feat`, `fix`, `docs`, `ci`,
`refactor`, `test`, `chore`. Examples:

```
feat(platforms): add opencode exporter
fix(sandbox): kill the whole process group on timeout
docs(readme): document the ClawHub subset
```

## What to add where

- A new platform target: a module under `src/packforge/platforms/`
  exporting `export(pack, out_dir, *, ctx)` decorated with
  `_register("<name>")`, plus tests in `tests/unit/test_export_targets.py`.
  Nothing upstream changes; the registry picks it up.
- A new skill for the pack: `pack/skills/<name>/SKILL.md` following the
  portable frontmatter subset (see `src/packforge/schema.py`), a
  `pack/tests/<name>.test.yaml` suite, and a `pack/manifest.yaml` entry.
  `packforge lint --pack-dir pack` and `packforge test --pack-dir pack`
  must both pass.
- A lint check: a function returning `list[Finding]` registered in the
  `CHECKS` registry (`src/packforge/lint.py`), with a stable E3xx code
  and a unit test pinning the code and message.

## Pull requests

- Keep PRs single-purpose; reference the issue they close.
- New behavior needs tests: unit test for the function, integration
  test for the pipeline stage it belongs to.
- Do not commit generated `dist/` output; CI builds and attaches it on
  tags.

## Reporting problems

Open an issue with the `packforge --version` output, the command you
ran, and the JSON output (`--json`). Security issues: see
[SECURITY.md](SECURITY.md) — do not open public issues for them.
