# Knowledge: GPAI obligations (Articles 53-55) and the downstream builder's evidence

## What counts as a GPAI model

A general-purpose AI model displays significant generality and is
capable of competently performing a wide range of distinct tasks and
can be integrated into downstream systems (Article 3(63)). GPAI
obligations have applied since 2 August 2025.

## Article 53 - every GPAI provider

* Keep **technical documentation** (Annex XI) before placing the model
  on the market, sufficient for the model to show compliance, and
  provide the information downstream providers need (Annex XII
  information: description, capabilities and limitations, and the
  modifications they may make).
* Put in place and publish a **policy on copyright**: respect the
  opt-outs for machine-readable replication of works (EU copyright
  law, including Article 4(3) of the DSM Directive text-and-data
  mining opt-out).
* Make publicly available a **sufficiently detailed summary** of the
  content used to train the model, without disclosing strategic or
  commercially sensitive information.

## Article 54 - authorised representative

Before placing a GPAI model on the EU market, a provider established
outside the Union must appoint an authorised representative in the
Union, who keeps the documentation, registers where required, and
cooperates with the AI Office and authorities.

## Article 55 - systemic-risk models

For models classified as having systemic risk (Article 51: the
10-to-the-25th-power FLOPs training-compute presumption, or Commission
designation), providers add: model evaluation and adversarial testing;
systemic-risk mitigation and serious-incident reporting to the AI
Office; and cybersecurity protection of model weights.

## The Code of Practice

The Commission's GPAI Code of Practice was published on 10 July 2025
and gives commitments mapped to Articles 53-55; following the code
creates a presumption of compliance for its covered parts. Providers
may alternatively demonstrate compliance directly.

## What a downstream builder should demand from a model provider

For every model embedded in a system placed on the EU market,
downstream providers should demand evidence and record it:

1. identification of the model, versions and the provider;
2. the Article 53 documentation set or the Annex XII information
   package with capability and limitation statements;
3. the copyright policy and the training-content summary as published;
4. for systemic-risk models: the evaluation/adversarial-testing
   evidence and incident-reporting arrangements;
5. the authorised-representative identity (Article 54);
6. terms on modification and redistribution, and the
   value-chain information duties the provider has towards you
   (Article 25(3) analogues for models).

Gaps in this evidence become your own documentation gaps when you ship
the downstream system. The `ai-act-gpai` skill turns the list into a
readiness checklist and a written evidence request to the model
provider.
