---
name: ai-act-technical-docs
description: Drafts Annex IV technical documentation skeletons with
  per-section completion checklists for high-risk AI systems. Use when
  a system is classified high-risk and its Article 11 documentation
  must be produced and kept for ten years.
license: Proprietary (pack) / MIT-0 (ClawHub free subset)
compatibility: Requires Python 3 for the skeleton generator.
metadata:
  version: 1.0.0
  pack: ai-act-kit
allowed-tools: Read, Write, Bash
---

## Overview

This skill generates the Annex IV technical documentation tree for a
high-risk system: the document sections the regulation names, each
with a completion checklist of the evidence a notified body or a
market surveillance authority would expect. It separates "document
exists" from "evidence attached" so progress is measurable.

## When to use this skill

Use when any of the following is true:

* a system was classified high-risk (Article 6(2) Annex III or
  Article 6(1) Annex I) and needs its Article 11 documentation;
* an acquisition or audit found missing or stale technical
  documentation;
* a substantially modified system needs its documentation refreshed
  before a new conformity assessment;
* the provider duty to keep documentation for 10 years (Article 18)
  needs a controlled document set with versions.

## Instructions

1. Confirm the tier decision exists (the `ai-act-risk-classifier`
   memo) - Annex IV documentation is owed for high-risk systems, and
   writing it for a minimal-tier system wastes the team's time.
2. Generate the skeleton with the helper:

   ```bash
   python3 scripts/annex4_skeleton.py <system-name>
   ```

   It prints the Annex IV sections with their evidence checklists
   (the section structure is summarised in knowledge file
   annex-4-outline.md, routed into references/ when compiled;
   sections 1 to 3 are the regulation's own wording).
3. Create one document per section in the tree of
   `references/doc-tree.md`, owned by the team that holds the
   evidence: development process notes from engineering, data
   governance from data engineering, risk management from the
   compliance function.
4. Fill sections in dependency order: 1 (system description and
   intended purpose) before 2 (elements and development), 2 before 3
   (monitoring and control), and the risk-management section before
   the post-market monitoring plan, because later sections cite the
   earlier ones.
5. Attach evidence, not statements: for the testing section, the test
   reports; for data governance, the dataset cards with provenance,
   statistics and bias analysis; for human oversight, the interface
   analysis and the assessor's sign-off.
6. Version the set: every document carries version, date, author and
   reviewer; changes are recorded in the change log section so the
   10-year record (Article 18) stays reconstructable.
7. Cross-check the final set against the current consolidated
   Annex IV on EUR-Lex before a conformity assessment: the outline
   here is a working aid, the regulation text is authoritative.

## Output

A technical documentation tree with the Annex IV sections as
documents, each carrying its evidence checklist and completion
status, plus a change log. The set feeds the conformity-route skill
as the evidence base of the internal-control assessment.
