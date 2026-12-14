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

Three sentences: what was built, why it matters, and the decision needed from
the reader.

<!-- source: human -->
## Why this matters

_To be completed by the reviewer._

<!-- source: facts -->
## Data at a glance

| Measure | Value |
|---|---|
| Parent company | |
| Subsidiaries found | |
| Countries | |
| Jurisdictions | |
| Lapsed registrations | |
| Data as of (GLEIF golden copy) | |

One or two sentences on what these numbers mean for a business reader.

<!-- source: facts -->
## How it works

Four plain steps:

1. **Fetch:** download the parent record and all subsidiaries from the public
   GLEIF API.
2. **Save:** keep the data only if every call succeeded; otherwise keep the
   last good copy.
3. **Profile:** count facts about the data and save them to `facts.json`.
4. **Document:** write this review from those facts, then check every number.

<!-- source: facts -->
## Speed and cost

| Measure | Value |
|---|---|
| API calls | |
| Retries | |
| Run time (seconds) | |
| Records fetched | |
| AI cost per run | Not measured in manual mode |

<!-- source: draft -->
## Risks

| What could go wrong | Why it matters to the business | What we do about it |
|---|---|---|
| A company is matched to the wrong record by name | A subsidiary is assigned to the wrong parent | Match on LEI. Use names only when the jurisdiction also matches |
| A company does not report its parent | The group looks smaller than it is | Count reporting exceptions separately; never treat them as zero |
| Old ownership links remain in GLEIF | Reports show companies the parent no longer owns | Flag entities missing from the latest 10-K for review |

Add a row for any issue the data shows, such as lapsed registrations or
missing values.

<!-- source: human -->
## Recommendation

_To be completed by the reviewer._

<!-- source: draft -->
## Open questions

Anything the data could not answer.