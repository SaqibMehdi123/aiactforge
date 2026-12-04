# Knowledge: actor roles under the AI Act

Roles determine who owes which obligations. The AI Act defines actors
in Article 3 and assigns duties in Chapter III, Section 3 (Articles
16-27) and Chapter V (Articles 53-55 for GPAI models).

## Provider - Article 3(3)

A natural or legal person, public authority, agency or other body that
develops an AI system or a general-purpose AI model, or has it
developed, and places it on the market or puts it into service under
its own name or trademark, for payment or free of charge. Even free,
open-source systems have providers. Providers carry the heaviest
duties: Articles 16-21 (quality management, technical documentation,
conformity assessment, registration, post-market monitoring and
incident reporting).

## Deployer - Article 3(4)

A natural or legal person using an AI system under its authority,
except for personal, non-professional activity. Deployers owe
Article 26 duties (use per instructions, monitoring, human oversight,
log retention) and, for certain categories, the Article 27 FRIA.

## Authorised representative - Article 3(9), duties Article 22

A person established in the Union appointed by written mandate to
perform provider tasks (keeping documentation, cooperating with
authorities). Non-EU providers need one before placing systems on the
EU market.

## Importer - Article 3(6), duties Article 23

A person established in the Union that places on the market an AI
system that bears a name or trademark of a person established outside
the Union. Importers verify the provider complied, label their own
identity on the system or its packaging, keep documentation and log
information, and cooperate on corrective actions.

## Distributor - Article 3(7), duties Article 24

A person in the supply chain, other than the provider or importer,
that makes an AI system available on the EU market. Distributors must
verify CE marking, EU declaration of conformity and registration
before making a system available, and act when a system they believe
is high-risk is not compliant.

## Role shifts to watch (Article 25 and related rules)

An organisation stops being a mere deployer and becomes a provider
when it:

* places the system on the market or into service under its own name
  or trademark;
* substantially modifies a system that remains high-risk or changes
  its intended purpose so that it becomes high-risk;
* specifies how the system is used in a way that changes its
  "intended purpose" as documented by the original provider.

Where a deployer only changes minor configuration parameters
permitted by the provider, it stays a deployer. Downstream providers
of systems embedding GPAI models also owe Article 25(3)-style
cooperation duties to pass information up and down the value chain.

## Practical mapping for an inventory row

For each system in the register, record every actor role the
organisation plays (it can be several, and they can differ per
deployment). The obligation matrix per role is in
obligations-matrix.md.
