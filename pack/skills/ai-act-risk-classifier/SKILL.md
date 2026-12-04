---
name: ai-act-risk-classifier
description: Classifies each AI system from the register into prohibited,
  high-risk (Article 6 and Annex III), transparency-only or minimal tier
  with a citable rationale per tier decision. Use when an inventory entry
  needs its tier decision recorded with evidence.
license: Proprietary (pack) / MIT-0 (ClawHub free subset)
compatibility: Requires Python 3 for the classification checklist helper.
metadata:
  version: 1.0.0
  pack: ai-act-kit
allowed-tools: Read, Write, Bash
---

## Overview

This skill turns a register row into a tier decision with a memo that
survives review: prohibited, high-risk via Article 6(1) (Annex I
products), high-risk via Annex III, transparency-only (Article 50), or
minimal. Every decision names the criterion applied and the evidence
for and against, so a later auditor can reconstruct the reasoning.

## When to use this skill

Use when any of the following is true:

* the register has rows still marked `unclassified`;
* a system is being procured and its tier must be known before
  purchase;
* a system materially changed (new data, new purpose, new users) and
  the old tier may no longer hold;
* a regulator, customer or auditor asks why a system was or was not
  treated as high-risk.

## Instructions

1. Confirm the row passed the ban screen first (the `ai-act-ban-check`
   skill); prohibited systems get redesign decisions, not tiers.
2. Prepare a system profile as in `assets/system-profile.json`
   (worked example shipped with the skill): domain of use, decision
   influenced, data used, whether it is embedded in a regulated
   product, and the organisation's role.
3. Classify by the two routes from knowledge file annex-3-domains.md
   (routed into references/ when compiled): first Article 6(1) - is
   the system a safety component of a product under Annex I
   harmonisation legislation subject to third-party assessment? Then
   Article 6(2) - does it match one of the eight Annex III areas?
4. Where an Annex III match looks arguable, apply the Article 6(3)
   filter honestly: narrow procedural task, improvement of a completed
   human activity, pattern detection a human could find, or
   preparatory-to-human-assessment. If the filter applies, remember
   Article 6(4) still requires documented justification,
   transparency duties and registration - the system is never
   invisible.
5. Run the helper to record the decision with its evidence:

   ```bash
   python3 scripts/checklist.py assets/system-profile.json
   ```

   It prints the tier with the Annex point and the evidence trail.
6. Write the classification memo per `references/classification-memo.md`
   citing the article numbers from knowledge file article-digest.md
   (routed into references/ when compiled). The memo template requires
   the plus/minus evidence list - do not delete the negative evidence;
   it is what makes the memo defensible.
7. Update the register row's `tier` field with the verdict and attach
   the memo reference.

## Output

A classification memo per system: tier with the applied criterion,
the Annex III point if applicable, the evidence for and against, the
6(3) filter analysis if used, and the dated decision with the decider
named. The register row is updated to match the memo.
