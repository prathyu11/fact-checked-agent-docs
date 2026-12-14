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

This report checks the subsidiaries of Hasbro, Inc. (LEI 549300NUB6D2R1ITYR45) in GLEIF data. An LEI, or Legal Entity Identifier, is the global ID for a legal entity. GLEIF is the foundation that publishes LEI data. The fetch returned 27 records, and the data lists 26 subsidiaries. No key fields are missing and there are no duplicates. The most important issue is that 9 subsidiary registrations are lapsed.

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
| Registration status breakdown | ISSUED: 17, LAPSED: 9 |
| Lapsed registrations | 9 |
| Entity status breakdown | ACTIVE: 26 |

A lapsed registration means the company stopped renewing its LEI, so its details may be out of date.

Corroboration level shows how GLEIF checked the data. "Fully corroborated" means the data was checked against an outside source, such as a company register. "Entity supplied only" means the data comes only from the company itself. The counts are FULLY_CORROBORATED: 25 and ENTITY_SUPPLIED_ONLY: 1.

<!-- source: facts -->
## Uniqueness

| Check | Count |
|---|---|
| Duplicate LEIs | 0 |
| Duplicate legal names | 0 |

<!-- source: facts -->
## Coverage

Subsidiaries by country, largest first. Countries use two-letter ISO codes. The subsidiaries cover 16 countries and 18 jurisdictions. A jurisdiction is the legal area where an entity is registered.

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

The golden copy is GLEIF's official daily snapshot of LEI data.

<!-- source: draft -->
## Issues and actions

| Issue | Records affected | Suggested action |
|---|---|---|
| Lapsed LEI registrations | 9 | Ask the Hasbro entity data owner to confirm whether these subsidiaries are still in use. If they are, renew their LEIs with the issuing organisation. |
| Data supplied only by the entity, not checked against an outside source | 1 | Identify the record and check its details against the local company register. |

Only issues the numbers above show are listed.

Open points for the reviewer:

- The fetch returned 27 records and the data lists 26 subsidiaries. The data does not say what the extra record is. It may be the parent, Hasbro, Inc., but this should be confirmed.
- The data does not name which subsidiaries are lapsed or which record is entity supplied only. A list of these entities is needed before acting.

<!-- source: human -->
## Sign-off

_To be completed by the reviewer._
