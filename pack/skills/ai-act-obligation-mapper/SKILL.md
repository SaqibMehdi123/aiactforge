---
name: ai-act-obligation-mapper
description: Maps obligations per actor role (provider, deployer,
  importer, distributor) and tier into an assignable matrix with an
  owner and due date per obligation. Use when the register is
  classified and compliance work must be assigned to real owners.
license: Proprietary (pack) / MIT-0 (ClawHub free subset)
compatibility: Requires Python 3 for the matrix helper.
metadata:
  version: 1.0.0
  pack: ai-act-kit
allowed-tools: Read, Write, Bash
---

## Overview

This skill converts the classified register into an obligation
matrix: one row per obligation, with the actor role that owes it, the
systems in scope, the named owner in the organisation, the due date
under the application timeline, and the status. It is where the
regulation turns into a work queue.

## When to use this skill

Use when any of the following is true:

* the register is classified and the question becomes "who does
  what by when";
* a new system joined and its obligations must be assigned;
* an audit asks for evidence that obligations have owners;
* the organisation's roles changed (a deployer became a provider by
  substantial modification, or a system is imported rather than
  built).

## Instructions

1. For every register row, list the actor roles the organisation
   plays (knowledge file actor-roles.md, routed into references/ when
   compiled). Roles can multiply: an organisation can be provider of
   one system and deployer of another.
2. For each role and tier, pull the obligation list from knowledge
   file obligations-matrix.md (routed into references/): providers
   owe the Article 16 family (quality management, Annex IV technical
   documentation, logging, conformity assessment, registration,
   post-market monitoring, incident reporting); deployers owe
   Article 26 duties plus the FRIA where applicable; importers and
   distributors owe their verification duties.
3. Assign every obligation a single accountable owner (a person or
   function, never "the team") and a due date from the application
   timeline: Article 50 transparency is already due; Annex III
   high-risk obligations are due 2 December 2027; Annex I
   product-embedded high-risk 2 August 2028. Date transparency work
   now even though the high-risk clock moved - the Omnibus moved
   deadlines, not the direction.
4. Build the matrix file in the form of `assets/roles.yaml` and run:

   ```bash
   python3 scripts/matrix.py assets/roles.yaml
   ```

   It prints one row per obligation with owner and due date, plus
   the counts per role.
5. Review the matrix in the format of
   `references/obligation-template.md` with each owner; unassigned
   or overdue rows become the standing agenda of the compliance
   review.
6. Track obligation status with the same vocabulary throughout:
   open, in progress, blocked, done, not-applicable (with the reason
   recorded - never a bare N/A).

## Output

An obligation matrix (YAML or spreadsheet) with one row per
obligation: article, obligation, actor role, systems in scope, owner,
due date, status, evidence link. The matrix is the input to the
deadline-navigator's readiness score.
