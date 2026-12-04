---
name: ai-act-fria
description: Drafts the Article 27 fundamental rights impact
  assessment for applicable deployers, with the affected-groups
  analysis the six required elements demand. Use when a deployer is a
  public body, a public-service private operator, or operates credit
  scoring or life and health insurance pricing systems.
license: Proprietary (pack) / MIT-0 (ClawHub free subset)
compatibility: Requires Python 3 for the section checklist helper.
metadata:
  version: 1.0.0
  pack: ai-act-kit
allowed-tools: Read, Write, Bash
---

## Overview

This skill drafts the fundamental rights impact assessment (FRIA)
that Article 27 requires before the first use of a high-risk system
by the covered deployers. It follows the six required elements
exactly, fills the affected-groups analysis with the persons and
groups in the specific context, and prepares the notification to the
market surveillance authority with the Commission's template in mind.

## When to use this skill

Use when the organisation as deployer is any of the following:

* a body governed by public law (ministries, municipalities,
  agencies, schools, hospitals, courts);
* a private entity providing public services (transport, energy,
  water, public communications);
* an operator of Annex III point 5(b) creditworthiness or credit
  scoring systems, or point 5(c) life and health insurance pricing
  systems.

Deployers of Annex III point 2 critical-infrastructure systems are
excluded from the FRIA duty. The FRIA rides the high-risk dates: due
before first use once Annex III obligations apply (2 December 2027),
but the analysis pays off from day one and existing systems get it
first.

## Instructions

1. Print the section checklist to drive the drafting:

   ```bash
   python3 scripts/fria_sections.py <system-name>
   ```

   It prints the six Article 27(1) elements with their prompts.
2. Draft element (a) from the deployer's own process description -
   the concrete workflow the system is used in, not the vendor's
   marketing description - citing the provider's instructions for
   use as required.
3. Draft element (b) with the honest period and frequency of use;
   element (c) with the categories of natural persons and groups
   likely to be affected in that specific context: who is scored,
   screened, monitored, or receives the output. Consider groups at
   particular risk in the context (applicants, minors, elderly,
  migrants, persons with disabilities) and say which are affected.
4. Draft element (d) - the specific risks of harm to those
   categories - by walking each group through the Charter of
   Fundamental Rights and Union values lens: dignity, equality,
   non-discrimination, data protection, effective remedy. Take into
   account the provider's Article 13 information, and do not soften
   findings; a FRIA that finds no risks reads as unperformed.
5. Draft element (e) from the human oversight measures actually
   implemented (the ones described in the instructions for use and
   verified in deployment), and element (f) with the measures if the
   risks materialise: internal governance, complaint mechanisms,
   escalation, suspension triggers.
6. Assemble per the template shape in knowledge file
   fria-guide.md (routed into references/ when compiled), then
   notify the market surveillance authority of the results using the
   Commission's published FRIA template; reuse existing assessments
   only where the context genuinely matches, and update when the
   system or its use changes.

## Output

A FRIA document with the six elements drafted, the affected-groups
analysis filled for the specific deployment, the residual-risk
statement, and the notification package for the market surveillance
authority. The document is attached to the register row and feeds
the readiness score.
