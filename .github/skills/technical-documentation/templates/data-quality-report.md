---
title: "Data Quality Report: Hasbro corporate hierarchy from GLEIF"
doc_type: data-quality-report
space: DATA
parent: Data Quality Reports
labels: [gleif, entity-data, hasbro, data-quality]
status: draft
approved_by:
last_synced:
sources: [data/facts.json, data/run_log.json]
---

# Data Quality Report: Hasbro corporate hierarchy from GLEIF

<!-- source: facts -->
## Summary

Two or three sentences: how many records were checked, and the most important
issue found, if any.

<!-- source: facts -->
## Completeness

Are the key fields filled in?

| Field | Records missing a value |
|---|---|
| Legal name | |
| Jurisdiction | |
| Legal form | |
| Legal address country | |
| Headquarters country | |

<!-- source: facts -->
## Validity

Are the records current?

| Check | Count |
|---|---|
| Registration status breakdown | |
| Lapsed registrations | |
| Entity status breakdown | |

Explain in one sentence what a lapsed registration means: the company stopped
renewing its LEI, so its details may be out of date.

<!-- source: facts -->
## Uniqueness

| Check | Count |
|---|---|
| Duplicate LEIs | |
| Duplicate legal names | |

<!-- source: facts -->
## Coverage

Subsidiaries by country, largest first.

<!-- source: facts -->
## Freshness

| Measure | Value |
|---|---|
| GLEIF golden copy date | |
| Fetched at | |

<!-- source: draft -->
## Issues and actions

| Issue | Records affected | Suggested action |
|---|---|---|

Only list issues the numbers above show.

<!-- source: human -->
## Sign-off

_To be completed by the reviewer._