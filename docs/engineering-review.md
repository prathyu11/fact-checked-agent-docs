---
title: "Engineering Review: Hasbro corporate hierarchy from GLEIF"
doc_type: engineering-review
space: DATA
parent: Engineering Reviews
labels: [gleif, entity-data, hasbro]
status: draft
approved_by:
last_synced:
sources: [data/facts.json, data/run_log.json]
---

# Engineering Review: Hasbro corporate hierarchy from GLEIF

<!-- source: draft -->
## Summary

The pipeline fetched Hasbro, Inc. and its subsidiaries from GLEIF. It found 26 subsidiaries across 16 countries and profiled the records for completeness, validity, uniqueness, and freshness. The reader should decide whether to review the 9 lapsed registrations before using the hierarchy for business decisions.

<!-- source: human -->
## Why this matters

_To be completed by the reviewer._

<!-- source: facts -->
## Data at a glance

| Measure | Value |
|---|---|
| Parent company | Hasbro, Inc. |
| Subsidiaries found | 26 |
| Countries | 16 |
| Jurisdictions | 18 |
| Lapsed registrations | 9 |
| Data as of (GLEIF golden copy) | 2026-12-13T16:00:00Z |

The 26 subsidiaries have 16 countries, 18 jurisdictions, and 9 lapsed registrations.

<!-- source: facts -->
## How it works

Four plain steps:

1. **Fetch:** download the parent record and all subsidiaries from the public GLEIF API.
2. **Save:** keep the data only if every call succeeded; otherwise keep the last good copy.
3. **Profile:** count facts about the data and save them to `facts.json`.
4. **Document:** write this review from those facts, then check every number.

<!-- source: facts -->
## Speed and cost

| Measure | Value |
|---|---|
| API calls | 2 |
| Retries | 0 |
| Run time (seconds) | 1.96 |
| Records fetched | 27 |
| AI cost per run | Not measured in manual mode |

<!-- source: draft -->
## Risks

| What could go wrong | Why it matters to the business | What we do about it |
|---|---|---|
| 9 registrations are lapsed | Subsidiary details may be out of date | Review renewal status and refresh the affected records |

<!-- source: human -->
## Recommendation

_To be completed by the reviewer._

<!-- source: draft -->
## Open questions

- The source data does not specify whether the 9 lapsed registrations are still in the current ownership structure.
