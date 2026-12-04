---
name: ai-act-ban-check
description: Screens systems and practices against the Article 5
  prohibited-use list and produces a defensible per-practice verdict
  trail. Use when onboarding an AI system into the register or
  reviewing a practice that could touch manipulation, scoring,
  biometrics or synthetic imagery.
license: Proprietary (pack) / MIT-0 (ClawHub free subset)
compatibility: Requires Python 3 for the screening helper.
metadata:
  version: 1.0.0
  pack: ai-act-kit
allowed-tools: Read, Write, Bash
---

## Overview

This skill runs the Article 5 screen: it walks the prohibited-practice
list, tests each candidate system against it, and writes a screening
report where every practice gets a verdict (PASS, BAN, or CHECK) with
the evidence that produced it. It is deliberately conservative: a
prohibition is not a documentation problem to fix, it is a stop.

## When to use this skill

Use when any of the following is true:

* a new AI system enters the inventory, before any other analysis;
* a system touches people: customers, employees, pupils, applicants;
* a practice involves biometrics, profiling, scoring, emotion
  inference or synthetic imagery of real persons;
* the organisation designs nudging, ranking or personalisation logic
  that materially shapes people's decisions;
* a procurer or authority asks for evidence that no prohibited
  practice is in use.

## Instructions

1. Prepare a practices file in the form of `assets/practices.yaml`
   (see the worked example shipped with the skill): one entry per
   candidate system or practice, with the organisation's role, the
   technique used, the persons affected, and the harm plausibly
   caused.
2. Read the prohibited list in knowledge file art5-prohibitions.md
   (routed into references/ when the pack is compiled) and confirm
   each verdict against the list's screening questions - do not rely
   on memory of the regulation.
3. Run the screening helper over the practices file:

   ```bash
   python3 scripts/ban_check.py assets/practices.yaml
   ```

   It prints one verdict line per practice with the Article 5
   sub-item it keys to, plus a summary block. Treat CHECK verdicts as
   open questions for the system owner, not as passes.
4. For every BAN verdict: record the stop decision, the system owner,
   and the remediation route (redesign, withdrawal, or a legal
   assessment if an exception such as medical/safety emotion
   detection might apply). Do not proceed to risk classification for
   a banned practice. Record all verdicts in the report format of
   `references/screening-protocol.md`.
5. For every PASS verdict: write one evidence sentence in the report
   naming what the system does and why no prohibition matches, so the
   verdict trail stays defensible.
6. Weight the exposure with knowledge file penalties-scale.md (routed
   into references/): Article 5 breaches sit in the highest fine tier,
  EUR 35 million or 7% of worldwide turnover, and two new
   prohibitions (non-consensual intimate imagery and child sexual
   abuse material generation) apply from 2 December 2026.

## Output

A screening report with a per-practice verdict table (practice,
Article 5 sub-item, verdict, evidence), the BAN list with owners and
remediation routes, and the CHECK list as questions for the next
review round. The report feeds the risk classifier for everything
that passed.
