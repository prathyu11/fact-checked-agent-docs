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

We built a small pipeline that pulls the Hasbro, Inc. corporate family from GLEIF, the Global Legal Entity Identifier Foundation, which runs the public register of legal entities. It gives us a repeatable, checked list of Hasbro subsidiaries, keyed by LEI (the global ID for a legal entity), instead of a list built by hand. We ask the reviewer to decide whether this output is good enough to use as a reference list, given that some subsidiary registrations have lapsed.

<!-- source: human -->
## Why this matters

_To be completed by the reviewer._

<!-- source: facts -->
## Data at a glance

| Measure | Value |
|---|---|
| Parent company | Hasbro, Inc. (LEI 549300NUB6D2R1ITYR45) |
| Subsidiaries found | 26 |
| Countries | 16 |
| Jurisdictions | 18 |
| Lapsed registrations | 9 |
| Data as of (GLEIF golden copy) | 2026-12-13T16:00:00Z |

Hasbro reports 26 subsidiaries to GLEIF, spread across 16 countries and 18 jurisdictions (the legal areas where a company is registered). All 26 are active companies, but 9 have a lapsed registration, which means they have not renewed their LEI record and their details may be out of date.

<!-- source: facts -->
## How it works

Four plain steps:

1. **Fetch:** download the parent record and all subsidiaries from the public
   GLEIF API.
2. **Save:** keep the data only if every call succeeded; otherwise keep the
   last good copy.
3. **Profile:** count facts about the data and save them to `facts.json`.
4. **Document:** write this review from those facts, then check every number.

The latest run finished with status `success`. No values were missing in the key fields (legal name, jurisdiction, legal form, legal address country, headquarters country), and there were 0 duplicate LEIs and 0 duplicate names.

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
| A company is matched to the wrong record by name | A subsidiary is assigned to the wrong parent | Match on LEI. Use names only when the jurisdiction also matches |
| A company does not report its parent | The group looks smaller than it is | Count reporting exceptions separately; never treat them as zero |
| Old ownership links remain in GLEIF | Reports show companies the parent no longer owns | Flag entities missing from the latest 10-K for review |
| 9 subsidiaries have a lapsed registration | Their address, name or ownership details may be stale | Show lapsed status next to each entity and ask the owner to confirm the details |
| 1 subsidiary is ENTITY_SUPPLIED_ONLY, meaning GLEIF has not checked its data against an outside source | Its details rest only on what the company itself reported | Mark it as lower confidence until it is corroborated |

<!-- source: human -->
## Recommendation

_To be completed by the reviewer._

<!-- source: draft -->
## Open questions

- Why have the 9 lapsed registrations not been renewed, and are those companies still owned by Hasbro? The data does not give a reason.
- The data does not say which subsidiary has ENTITY_SUPPLIED_ONLY corroboration in this summary. The entity list should be checked.
- The facts do not include a count of reporting exceptions (companies that decline to report a parent), so we cannot say whether the group is larger than shown.
- We have not compared this list with Hasbro's latest 10-K filing. That comparison is needed to spot old or missing links.
- AI cost per run is not measured in manual mode.
- The facts do not show whether the subsidiaries are direct or indirect children of the parent.
