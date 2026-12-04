# Knowledge: Annex III high-risk areas and the Article 6 filters

Article 6 defines the high-risk tier in two ways, and both routes
converge on the same obligations (Annex IV documentation, Article 9
risk management, conformity assessment, registration).

## Route 1 - Article 6(1): safety component of regulated products

An AI system is high-risk where it is intended to be used as a safety
component of a product, or is itself a product, covered by Union
harmonisation legislation listed in Annex I (machinery, toys, medical
devices, elevators, pressure equipment, radio equipment, vehicles,
aviation, marine equipment and similar), and that product is subject
to third-party conformity assessment under that legislation.

## Route 2 - Article 6(2): the Annex III list

An AI system is high-risk where it falls under one of the Annex III
areas:

1. **Biometrics** - remote biometric identification systems (not the
   prohibited real-time uses), biometric categorisation, emotion
   recognition (outside the prohibited settings).
2. **Critical infrastructure** - AI as a safety component in the
   management and operation of critical digital infrastructure, road
   traffic, or the supply of water, gas, heating or electricity.
3. **Education and vocational training** - systems for admission,
   evaluation of learning outcomes, assessing the appropriate level of
   education a person should receive, monitoring and proctoring tests,
   detecting prohibited behaviour during tests.
4. **Employment and workers management** - systems used for recruitment
   or selection (targeted ads, screening/filtering applications,
   evaluating candidates), decisions on promotion/termination, task
   allocation based on behaviour or measured traits, monitoring and
   evaluating performance and behaviour.
5. **Access to essential private and public services and benefits** -
   AI used by public authorities to evaluate eligibility for public
   assistance benefits and services, evaluate creditworthiness of
   natural persons (with an exception for financial-institution fraud
   detection), and risk assessment and pricing in life and health
   insurance.
6. **Law enforcement** - risk assessment of becoming a victim of
   criminal offences, polygraphs and similar tools, evaluation of the
   reliability of evidence in criminal proceedings, individual
   criminal profiling, crime analytics predicting offences.
7. **Migration, asylum and border control** - examination of visa,
   asylum and entry eligibility applications, assessment of eligibility
   for emergency humanitarian aid, lie and emotion detection in
   interviews, biometric identification/verification at borders.
8. **Administration of justice and democratic processes** - AI used by
   judicial authorities for researching and interpreting facts and the
   law and applying the law to concrete facts, and AI intended to
   influence the outcome of elections or voter behaviour.

## The Article 6(3) filter (with care)

An Annex III system is NOT high-risk where it does not pose a
significant risk of harm to health, safety or fundamental rights,
including by materially influencing decision-making, if one of these
holds:

* it performs a narrow procedural task (converting documents, sorting
  data, detecting duplicates);
* it improves the result of a previously completed human activity
  (text editing, translation);
* it detects patterns in data that a human could reasonably find
  (stock recommendations, sound segmentation);
* it is only preparatory to a human assessment (pattern highlighting
  for a human reviewer).

Even where the 6(3) filter seems to fit, Article 6(4) still obliges
the provider to document the justification, fulfil transparency
obligations, register the system in the EU database, and stay out of
the biometric 6(2) categories. If the system profiles individuals,
scores them, or shapes access to services, treat the filter with
suspicion and classify as high-risk.

## Confidence scoring for classification memos

When the classification is not clear-cut, record for each candidate
area: matching Annex III point, role of the organisation, decision
influenced, data used, and a plus/minus evidence list. A memo that
shows its reasoning survives regulatory scrutiny better than a bare
tier verdict; the `ai-act-risk-classifier` skill automates this.
