# Register schema (ai-act-inventory)

One row per AI system. YAML list form (CSV: same columns).

| Field | Required | Content |
| --- | --- | --- |
| `system` | yes | Stable name of the system or application. |
| `owner` | yes | Responsible person or function. |
| `purpose` | yes | One-sentence business purpose. |
| `roles` | yes | Roles the organisation plays for this system: provider, deployer, importer, distributor, authorised-representative. |
| `tier` | yes after review | prohibited / high-risk-annex3 / high-risk-annex1 / transparency / gpai-model / minimal. Initially `unclassified`. |
| `data_categories` | yes | Personal data categories and special categories if any; non-personal inputs summarised. |
| `placed_on_market` | one date field | Date the organisation (as provider) placed it on the EU market, if any. |
| `in_service_since` | yes | First date the system went into service for the organisation. |
| `retired` | optional | Date, if the system was withdrawn. |
| `status` | yes | one of active, planned, retired, blocked. |
| `notes` | optional | Anything the next reviewer needs. |

YAML example:

```yaml
- system: helpdesk-copilot
  owner: IT Service Management
  purpose: drafts answers for support agents
  roles: [deployer]
  tier: unclassified
  data_categories: [support tickets, customer email addresses]
  in_service_since: 2025-11-03
  status: active
```

Audit rules the helper applies: every required field present and
non-empty; `tier` may be `unclassified` only while a row is new;
`roles` must be a non-empty list; dates parse as ISO dates.
