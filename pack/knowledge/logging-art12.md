# Knowledge: logging and record-keeping (Article 12)

Article 12 requires that high-risk AI systems technically allow the
automatic recording of events (logs) over the system lifetime. Logs
must enable:

* tracing the system's functioning relevant to its intended purpose;
* monitoring of the operation as required by Article 26(5), the
  deployer's monitoring duty;
* for systems whose outputs are decisions or inputs to decisions, the
  ability to address the transparency duties owed to affected persons.

## Retention

* Providers keep the automatically generated logs under their control
  for at least six months (Article 19(1)).
* Deployers keep the logs under their control for at least six months
  (Article 26(6)).
* Technical documentation is kept for 10 years from placement on the
  market (Article 18(1)) - logs and documentation have different
  clocks; do not conflate them.

## Event schema a supervising authority can read

A defensible log design records, per event: timestamp with UTC
offset; system and component identifiers; references to inputs (not
necessarily raw personal data); model and component versions; the
output or decision reference; confidence where the system emits it;
the human-oversight action taken (approve, override, reject); and the
human actor performing it. Logs must be protected against
unauthorised modification and, where personal data is involved,
reconciled with the GDPR lawful basis for the log itself.

## Common failure patterns found in reviews

* logging exists only in the application layer, so infrastructure
  failures are invisible;
* decisions are logged without the input references, so no replay or
  audit is possible;
* human-oversight actions are logged as a different stream, so the
  linkage between decision and oversight is unauditable;
* retention shorter than six months, or retention defined only for
  one actor while both control parts of the pipeline.

The `ai-act-logging-transparency` skill drafts the log schema and the
Article 50 transparency policy; transparency duties are summarised in
transparency-art50.md.
