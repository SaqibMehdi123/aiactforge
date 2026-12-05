# Security policy

## Supported versions

| Version | Supported |
|---------|-----------|
| 1.0.x   | yes       |

## Reporting a vulnerability

Report vulnerabilities privately to **saqibmehdi234@gmail.com** or use
GitHub's private vulnerability reporting on this repository
(Report a vulnerability -> Security tab). Please do not open public
issues for suspected security problems.

Include: the command or pack input involved, the `packforge --version`
output, and a minimal reproduction. You will receive an acknowledgement
within 72 hours and a fix timeline once the report is confirmed.

## Scope notes

`packforge` executes skill scripts inside a hardened sandbox
(temporary HOME, whitelisted environment, network denial via user
namespaces where the platform provides them, 30-second group-kill
timeout, output caps). Crafted skill packs remain the primary attack
surface: sandbox escapes and checks bypasses are in scope, as are
checksum/reproducibility regressions and secret-leak paths in the lint
engine.

## Disclosure

Coordinated disclosure: fixes land first, then a CHANGELOG entry and a
GitHub Security Advisory credit for the reporter.
