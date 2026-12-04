# Knowledge: obligations matrix by actor role and tier

Obligations under Regulation (EU) 2024/1689, by actor. High-risk
obligations apply from 2 December 2027 (Annex III systems) and
2 August 2028 (Annex I product-embedded systems) per the Digital
Omnibus; transparency and prohibited-practice duties are already in
force.

## Providers of high-risk systems - Article 16 and neighbours

* Quality management system compliant with Article 17.
* Technical documentation per Article 11/Annex IV, kept 10 years
  (Article 18).
* Automatic logging capability over the system lifetime
  (Article 12/19; logs under provider control kept at least 6 months).
* Instructions for use per Article 13.
* Human oversight design and accuracy/robustness/cybersecurity
  requirements (Articles 14, 15).
* Corrective actions and information duty (Article 20).
* Cooperation with authorities (Article 21).
* Appoint an authorised representative if established outside the EU
  (Article 22).
* Conformity assessment (Article 43), EU declaration of conformity
  (Article 47), CE marking (Article 48), registration in the EU
  database (Article 49).
* Post-market monitoring plan (Article 72) and serious incident
  reporting (Article 73).

## Deployers of high-risk systems - Article 26

* Use the system per the provider's instructions for use.
* Assign human oversight to competent, trained persons.
* Ensure input data is relevant and sufficiently representative for
  the intended purpose, insofar the deployer controls it.
* Monitor operation and, on reasonable suspicion of risk, suspend the
  system and inform the provider and market surveillance authority.
* Keep automatically generated logs under deployer control for at
  least six months.
* Inform workers' representatives before using a high-risk system at
  the workplace.
* For public bodies, public-service private operators, and the
  Annex III 5(b)/(c) credit-scoring and life/health insurance pricing
  systems: perform the Article 27 FRIA before first use.

## Importers - Article 23; Distributors - Article 24

* Importers: verify provider compliance (documentation, CE marking,
  declaration), label their own identity, keep documentation, inform
  authorities when they believe a system is non-compliant, cooperate
  on corrective action.
* Distributors: verify CE marking, declaration of conformity and
  registration before making available; pass information to providers
  and authorities on compliance problems.

## Authorised representatives - Article 22

* Keep documentation at authorities' disposal, register the system,
  answer justified requests, cooperate on corrective actions.

## GPAI model providers - Articles 53-55

See gpai-code.md for the full card (documentation, copyright policy,
training-content summary; systemic-risk models add evaluation,
adversarial testing, incident reporting and cybersecurity).

## Transparency tier (all providers/deployers of affected systems)

Article 50 duties already apply since 2 August 2026: interaction
disclosure, synthetic-content marking, deepfake disclosure,
emotion-recognition and biometric-categorisation disclosure. See
transparency-art50.md.

## Mapping to an assignable matrix

Every obligation row above becomes a matrix cell: obligation, actor
role, responsible owner (person and function), system or model scope,
status, and due date. The `ai-act-obligation-mapper` skill drives the
assignment; the free subset version ships without it.
