---
name: ai-act-inventory
description: Builds and maintains the organisation-wide AI systems register
  capturing system, role, data and lifecycle fields, and produces the gap
  list that every other AI Act Kit skill consumes. Use when the
  organisation has no current AI inventory or needs it audited.
license: Proprietary (pack) / MIT-0 (ClawHub free subset)
compatibility: Requires Python 3 for the register audit helper.
metadata:
  version: 1.0.0
  pack: ai-act-kit
allowed-tools: Read, Write, Bash
---

## Overview

This skill creates and audits the AI systems register: one row per AI
system or GPAI-powered application, with the fields that downstream
skills need - risk tier, actor roles played, data categories, lifecycle
dates, and the obligations they trigger. It is the entry point of the
EU AI Act readiness workflow: the ban screen, the risk classifier and
the obligation mapper all key off register rows.

## When to use this skill

Use when any of the following is true:

* the organisation cannot produce a current list of AI systems in use
  or in procurement;
* an audit, diligence or customer questionnaire asks for an AI
  inventory;
* the AI Act deadline plan needs a baseline count of systems in scope;
* new systems were adopted since the last review, or teams self-serve
  AI tooling without a register entry.

## Instructions

1. Create the register in the format of `references/register-schema.md`
   (CSV or YAML; the schema documents every field and its purpose).
   One row per system; include systems built in-house, bought,
  embedded in products, and GPAI-based assistants built by staff.
2. Collect systems from procurement records, expense reports for AI
   tools, the security review queue, data-processing records (GDPR
   Art. 30 records are the fastest starting point), and interviews
   with each function.
3. For each row, capture at minimum: system name and owner; business
   purpose; provider and deployer roles the organisation plays (see
   knowledge file actor-roles.md, routed into references/ when
   compiled); data categories used; lifecycle dates (placed in
   service, planned, retired); and current compliance status.
4. Run the audit helper over the register file:

   ```bash
   python3 scripts/register_audit.py assets/register.yaml
   ```

   It prints a gap list: missing fields per row, systems without an
   owner, and rows whose tier or role fields are empty.
5. Fill the gaps by asking the row's owner; do not guess silently - an
   "unknown" value in the register is a finding for the readiness
   report, not a substitute for an answer.
6. Baseline rule for the AI Act dates: systems placed on the EU market
   or put into service are assessed against the application timeline
   in knowledge file deadlines-timeline.md (routed into references/).
   Two dates matter most for planning now: Article 50 transparency is
   already in force, and Annex III high-risk obligations bite on
   2 December 2027.
7. Export the register in the machine-readable schema and hand it to
   the next skill in the chain.

## Output

An updated register file (CSV or YAML per `references/register-schema.md`)
plus a gap list with one line per finding, each naming the register row
and the field to resolve. The gap list is the input queue for the
ban-check and risk-classifier skills.
