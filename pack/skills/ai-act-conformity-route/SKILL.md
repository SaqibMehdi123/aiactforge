---
name: ai-act-conformity-route
description: Determines the conformity assessment route (Article 43),
  the CE marking and registration steps, and drafts the Article 47
  declaration of conformity content as a step plan with checklists.
  Use when a high-risk system is documented and ready for assessment.
license: Proprietary (pack) / MIT-0 (ClawHub free subset)
compatibility: Requires Python 3 for the route helper.
metadata:
  version: 1.0.0
  pack: ai-act-kit
allowed-tools: Read, Write, Bash
---

## Overview

This skill turns the classification and documentation into the
assessment plan: which route Article 43 prescribes (notified body for
the Annex III biometric point; internal control for the other Annex
III points including credit scoring and insurance pricing; the
sectoral product route for Annex I systems), the declaration of
conformity content under Article 47, the CE marking under
Article 48, and registration under Article 49.

## When to use this skill

Use when any of the following is true:

* Annex IV documentation exists for a high-risk system and the
  assessment must be scheduled against the 2 December 2027 (Annex
  III) or 2 August 2028 (Annex I) dates;
* a system was substantially modified and must be re-assessed;
* a notified body asks which route the provider intends to follow;
* the declaration of conformity must be drawn up or refreshed.

## Instructions

1. Determine the route with the helper over the same system profile
   used for classification:

   ```bash
   python3 scripts/route_check.py assets/system-profile.json
   ```

   It prints the route decision with its Article 43 basis and the
   step plan. Verify against knowledge file conformity-routes.md
   (routed into references/ when compiled) - routes are
   route-critical: a self-assessment where a notified body is
   required is an invalid assessment.
2. Walk the step plan in this order: complete Annex IV documentation;
   implement the quality management system (Article 17) if you are
   the provider; run the assessment evidence collection; draw up the
   Article 47 declaration using the checklist in
   `references/declaration-checklist.md`.
3. For the internal-control route, the technical documentation plus
   the QMS documentation is the assessment record; annex the test
   reports and the risk-management residual analysis to it.
4. For the notified-body route (Annex III point 1 biometric
   systems), contact candidates early: notified body capacity for
   AI Act assessments was still ramping through 2026, and the
   assessment lead time belongs in the plan.
5. After a passing assessment: affix CE marking per Article 48
   (visible, legible, indelible for high-risk systems), register
   the system in the EU database (Article 49) as provider or, for
   non-EU providers, through the authorised representative, and keep
   the declaration with each system or its instructions for use for
   10 years.
6. Record the substantial-modification policy now: changes outside
   the pre-determined set documented in Annex IV trigger a fresh
   assessment (and usually make the modifying organisation the
   provider).

## Output

A conformity route memo: the Article 43 route with its basis, the
step plan with dates and owners, the Article 47 declaration draft
from the checklist, and the CE marking and registration steps. The
memo closes the loop the technical-docs skill opened.
