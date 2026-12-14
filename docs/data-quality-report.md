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

The report checked 26 subsidiary records for Hasbro, Inc. The most important issue is that 9 registrations are lapsed.

<!-- source: facts -->
## Completeness

Are the key fields filled in?

| Field | Records missing a value |
|---|---|
| Legal name | 0 |
| Jurisdiction | 0 |
| Legal form | 0 |
| Legal address country | 0 |
| Headquarters country | 0 |

<!-- source: facts -->
## Validity

Are the records current?

| Check | Count |
|---|---|
| Registration status breakdown: ISSUED | 17 |
| Registration status breakdown: LAPSED | 9 |
| Lapsed registrations | 9 |
| Entity status breakdown: ACTIVE | 26 |

A lapsed registration means the company stopped renewing its LEI, so its details may be out of date.

<!-- source: facts -->
## Uniqueness

| Check | Count |
|---|---|
| Duplicate LEIs | 0 |
| Duplicate legal names | 0 |

<!-- source: facts -->
## Coverage

Subsidiaries by country, largest first.

| Country | Subsidiaries |
|---|---|
| US | 4 |
| CA | 3 |
| GB | 3 |
| NL | 3 |
| HK | 2 |
| CN | 1 |
| CO | 1 |
| IE | 1 |
| AE | 1 |
| ES | 1 |
| PE | 1 |
| PL | 1 |
| CH | 1 |
| DE | 1 |
| CL | 1 |
| FR | 1 |

<!-- source: facts -->
## Freshness

| Measure | Value |
|---|---|
| GLEIF golden copy date | 2026-12-13T16:00:00Z |
| Fetched at | 2026-12-14T01:06:45.433940+00:00 |

<!-- source: draft -->
## Issues and actions

| Issue | Records affected | Suggested action |
|---|---|---|
| Lapsed LEI registrations | 9 | Review renewal status and refresh the affected records. |

<!-- source: human -->
## Sign-off

_To be completed by the reviewer._
