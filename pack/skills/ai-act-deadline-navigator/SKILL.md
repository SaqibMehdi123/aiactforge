---
name: ai-act-deadline-navigator
description: Tracks obligations against the official AI Act application
  dates from February 2025 through August 2028 (post-Digital-Omnibus
  timeline) and produces a readiness gap report with a dated score.
  Use when planning the compliance calendar or reporting readiness.
license: Proprietary (pack) / MIT-0 (ClawHub free subset)
compatibility: Requires Python 3 for the readiness scorer.
metadata:
  version: 1.0.0
  pack: ai-act-kit
allowed-tools: Read, Write, Bash
---

## Overview

This skill is the calendar and the scoreboard: it walks the
application timeline of the AI Act as amended by the Digital Omnibus
(Regulation (EU) 2026/1744), weights the organisation's milestones
against it, and produces a readiness gap report with a dated score
that management can act on. Dates are what make the other nine
skills' outputs decisions instead of intentions.

## When to use this skill

Use when any of the following is true:

* the compliance plan needs its calendar and the next three review
  dates;
* management asks "how ready are we" and wants a number that moves;
* a milestone slipped and the knock-on dates must be re-derived;
* a quarterly or board report needs a dated readiness statement.

## Instructions

1. Build the milestones file in the form of `assets/milestones.yaml`
   (worked example shipped with the skill): every milestone from the
   obligation matrix with its due date from the official timeline
   and its status.
2. Re-derive the due dates only from the post-Omnibus timeline in
   knowledge file deadlines-timeline.md (routed into references/ when
   compiled) - do not copy pre-2026 blog tables, which still carry
   the pre-Omnibus August 2026 high-risk date. The load-bearing
   dates: Article 50 transparency in force since 2 August 2026; the
   new prohibitions and marking grace on 2 December 2026; Annex III
   high-risk obligations 2 December 2027; Annex I product-embedded
   high-risk 2 August 2028.
3. Score the readiness with the helper:

   ```bash
   python3 scripts/readiness.py assets/milestones.yaml
   ```

   It prints one line per milestone with its lateness or headroom, a
   READINESS score, and the next due dates. Overdue Article 50 or
   Article 5 items are live exposure and weight the heaviest (see
   knowledge file penalties-scale.md, routed into references/).
4. Write the gap report per `references/readiness-report.md`: for
   every open milestone, the gap, the owner from the obligation
   matrix, the decision needed, and the re-planned date. A
   milestone without an owner or a decision is an escalation, not a
   finding to soften.
5. Re-run after every compliance review or major change; the score
   history (same file, appended rows) is the trend line for
   management.
6. Review the plan quarterly against the consolidated EUR-Lex text
   and the Commission AI Act Service Desk timeline; implementing acts
   and standards keep arriving, and the plan absorbs them as new
   milestones.

## Output

A readiness gap report: milestone table with due dates and lateness,
the READINESS score with its date, the top three decisions needed,
and the score history for trend. The report is the standing
management artifact of the whole kit.
