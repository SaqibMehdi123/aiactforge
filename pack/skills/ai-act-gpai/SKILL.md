---
name: ai-act-gpai
description: Assesses general-purpose AI model obligations under
  Articles 53-55 and produces the evidence request a downstream
  builder should send to the model provider. Use when the
  organisation embeds third-party GPAI models into systems it ships.
license: Proprietary (pack) / MIT-0 (ClawHub free subset)
compatibility: Requires Python 3 for the evidence checklist helper.
metadata:
  version: 1.0.0
  pack: ai-act-kit
allowed-tools: Read, Write, Bash
---

## Overview

This skill maps the GPAI obligations that have applied since
2 August 2025 (Articles 53-55, the Code of Practice published
10 July 2025) onto the organisation's model portfolio, and drafts the
evidence request the downstream builder sends to each model
provider: the technical documentation and Annex XII information, the
copyright policy, the training-content summary, and for
systemic-risk models the evaluation, adversarial-testing and
incident-reporting evidence.

## When to use this skill

Use when any of the following is true:

* the organisation builds systems on third-party GPAI models (APIs,
  hosted models, open-weight models) and ships them to customers or
  branches;
* a procurement or vendor review must check whether model providers
  are compliant;
* an internal model is being published and may itself be a GPAI model
  with provider duties;
* a customer questionnaire asks for the AI Act posture on the
  underlying models.

## Instructions

1. List the model portfolio in the form of `assets/models.yaml`
   (worked example shipped with the skill): model, provider, use
   mode, integration type, and whether systemic-risk applies (the
   10-to-the-25th FLOPs training presumption or a designation).
2. Read the obligations from knowledge file gpai-code.md (routed
   into references/ when compiled): Article 53 documentation,
   copyright policy and training summary; Article 54 authorised
   representative; Article 55 additions for systemic-risk models.
3. Generate the evidence checklist and the request letter draft:

   ```bash
   python3 scripts/gpai_evidence.py assets/models.yaml
   ```

   It prints per-model evidence items with their article basis and
   a ready-to-send request block.
4. Send the requests per `references/evidence-request.md`, dating
   each and recording the answer in the register. Gaps in the
   provider's evidence become your own documentation gaps when you
   ship the downstream system - track them in the obligation
   matrix.
5. For models under your own provider duty, mirror the checklist
   onto your own release process: documentation before placing on
   the market, copyright policy published, training summary public,
   authorised representative appointed when outside the Union.
6. Record the value-chain flow: what you tell the model provider
   about your integration (they owe cooperation duties), and what
   you pass downstream to your customers.

## Output

A GPAI readiness checklist per model (obligation, evidence, status,
gap), the evidence request letters, and the register rows updated
with model compliance status. The checklist closes the loop for
systems that embed models and are themselves classified high-risk.
