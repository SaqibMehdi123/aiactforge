# Obligation matrix template

One row per obligation; the matrix is the compliance work queue.

| Field | Content |
| --- | --- |
| `article` | the AI Act article imposing the obligation |
| `obligation` | one-sentence statement of the duty |
| `role` | provider / deployer / importer / distributor / authorised-representative |
| `systems` | register rows in scope |
| `owner` | accountable person or function |
| `due` | date derived from the application timeline |
| `status` | open / in-progress / blocked / done / not-applicable |
| `evidence` | link to the artifact proving the status |

Rules: every row carries exactly one owner; "not-applicable" rows keep
a reason; overdue rows carry the blocker and the requested decision;
the matrix is re-baselined whenever the register changes.
