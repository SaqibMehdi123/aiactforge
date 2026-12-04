# packforge / ai-act-kit

**AI Act Kit** is a premium, maintained vertical skill pack for EU AI Act
compliance readiness. **packforge** is its Python toolchain: it validates,
tests, compiles and packages the pack for four agent platforms
(Anthropic Agent Skills, skills.sh, OpenClaw/ClawHub, Cursor).

Specifications: `AI_Act_Kit_SRS_v1.0.pdf` and `AI_Act_Kit_SDS_v1.0.pdf`.

## Status - module M1 (core foundations) delivered

| Module | Scope | Status |
|--------|-------|--------|
| M1 | canonical model, loader, schema validator, fixtures, tests | delivered |
| M2 | lint engine + CLI | pending review gate G1 |
| M3 | test harness | planned |
| M4 | platform exporters | planned |
| M5 | packaging and release | planned |
| M6 | the ten AI Act skills + knowledge base | planned |
| M7 | CI + distribution docs | planned |

Delivery protocol: after every module, implementation stops for the
product owner's review (gates G1-G7) before the next module starts.

## Install (development)

```bash
cd ai-act-kit
pip install -e ".[dev]"
pytest --markers unit,integration
```

## Quick check of module M1

```python
from pathlib import Path
from packforge.loader import load_pack
from packforge.schema import validate_pack

pack = load_pack(Path("tests/fixtures/packs/mini"))
print(pack.skill_names)              # ('demo-a', 'demo-b')
print(validate_pack(pack, strict=True))  # [] - clean
```

## Licensing

The toolchain is MIT-licensed (see LICENSE). The AI Act Kit pack content
is proprietary by default; the ClawHub distribution subset ships as MIT-0
per that registry's terms.

AI Act Kit is decision-support tooling: it structures compliance work and
its outputs are drafts for professional review, not legal advice.
