---
name: ai-act-logging-transparency
description: Designs Article 12 event logs for high-risk systems and
  Article 50 transparency measures including synthetic-content
  marking. Use when a high-risk deployment needs its logging schema or
  any AI system touching people needs disclosure and marking design.
license: Proprietary (pack) / MIT-0 (ClawHub free subset)
compatibility: Requires Python 3 for the schema helper.
metadata:
  version: 1.0.0
  pack: ai-act-kit
allowed-tools: Read, Write, Bash
---

## Overview

This skill produces two artifacts: the event-log schema for a
high-risk system (Article 12 - automatic recording over the system
lifetime, readable enough to survive an authority's inspection) and
the transparency register (Article 50 - who must be told what, and
how synthetic content is marked). Both duties are already live or
imminent for most organisations: Article 50 has applied since
2 August 2026.

## When to use this skill

Use when any of the following is true:

* a high-risk system moves toward deployment and its logging must be
  designed in, not bolted on;
* the organisation ships chatbots, synthetic voice, generated images
  or video, or deepfake-adjacent tooling;
* an audit or customer asks how the organisation proves disclosure or
  content marking;
* existing logs fail review: no input references, no oversight
  linkage, or retention under six months.

## Instructions

1. For the logging side, design per the Article 12 card in knowledge
   file logging-art12.md (routed into references/ when compiled):
   event schema fields, retention split between provider and
   deployer (both at least six months), and protection against
   unauthorised modification.
2. Draft the log schema with the helper over the systems list:

   ```bash
   python3 scripts/log_schema.py assets/systems.yaml
   ```

   It prints the canonical event header (CSV form) and per-system
   transparency rows from the register data.
3. For the transparency side, work the four Article 50 duty families
   from knowledge file transparency-art50.md (routed into
   references/): direct interaction disclosure, synthetic content
   marking in machine-readable form, deepfake disclosure by the
   deployer, and emotion-recognition/biometric-categorisation
   disclosure. Grace-period note: systems placed on the market
   before 2 August 2026 had until 2 December 2026 to implement the
   marking duty.
4. Build the transparency register in the form of
   `references/log-schema.md`: one row per system naming the duty
   family, the mechanism implemented (banner text, metadata field,
  watermark, disclosure screen) and the evidence proving it works
   (marked sample, screenshot, disclosure copy).
5. Reconcile with the GDPR: log personal data needs a lawful basis
   and retention alignment; disclosures must not leak special
   categories unnecessarily. Where a DPIA exists, cross-reference it
   instead of duplicating analysis.
6. Wire the log schema into the obligation matrix (the
   `ai-act-obligation-mapper` skill) with owners for retention and
   periodic review.

## Output

A log schema (canonical event header plus retention and protection
notes) and a transparency register with per-system duty families,
mechanisms and evidence. Both artifacts cite their articles and are
attached to the register rows they belong to.
