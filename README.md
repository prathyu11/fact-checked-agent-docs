# fact-checked-agent-docs

An agent skill that writes standard technical documents from verified data facts, a check that every number in those documents is true, and a publisher that sends only checked documents to Confluence.

The example dataset is Hasbro's corporate hierarchy from [GLEIF](https://www.gleif.org), the free public registry of legal entities.

## Why

AI-written documentation reads well and is often wrong in small ways: a count off by one, a number from the wrong table. People trust it because it sounds sure. This kit makes the agent write only from facts that code measured, and checks every number before a document goes anywhere.

## How it works

```
GLEIF API ──► fetch_gleif.py ──► data/hasbro_gleif.json + run_log.json
                                          │
                               profile_data.py ──► data/facts.json
                                          │
             technical-documentation skill (agent) ──► docs/*.md
                                          │
                                     check.py ──► faithfulness score, PASS / FAIL
                                          │
                                  md_to_wiki.py ──► Confluence page plan (dry run)
```

1. **Fetch** Hasbro's LEI record and all its subsidiaries from the GLEIF API.
2. **Profile** the data: counts, countries, missing values, lapsed registrations, duplicates. The results go to `facts.json`, the only source of numbers the agent may use.
3. **Write** documents with one agent skill (`.github/skills/technical-documentation`). It has two templates: an engineering review and a data quality report. Each section is marked as written by the agent from facts, drafted by the agent for review, or owned by a person.
4. **Check** each document: every number must exist in the facts, every template section must be present, and an approved document must name its approver.
5. **Publish** (dry run): each document's front matter decides where its page goes. The tool prints the plan and a preview of the converted page.

## Run it

```bash
python3 scripts/fetch_gleif.py
python3 scripts/profile_data.py
# In VS Code chat (agent mode): "write the data quality report"
python3 scripts/check.py docs/data-quality-report.md
python3 scripts/md_to_wiki.py docs/*.md
python3 -m pytest -q tests/
```

No packages are needed to run the scripts. Tests need `pytest`.

## Evals

| Metric | Where it comes from |
|---|---|
| Faithfulness | `check.py`: numbers in agent-written sections verified against `facts.json` and `run_log.json` |
| Latency | `run_log.json`: duration of each fetch run |
| Cost per run | GLEIF is free. The AI step's cost is not measured when the skill is run by hand in VS Code chat |

## Guardrails

- **Approval:** the agent always writes `status: draft` and never fills `approved_by`. A document marked approved without an approver, or with a reviewer's section still empty, fails the check.
- **Publishing:** a document that fails the check is refused. Pages can only go to allowed Confluence spaces. The publisher has no delete code.
- **Stale data:** profiling refuses to run if the last fetch failed, so old or partial data never becomes facts.

## Failure recovery

- The fetch retries temporary errors (rate limits, server errors, timeouts) with backoff, and stops at once on permanent ones such as a wrong LEI.
- Data files are written all or nothing. A failed run keeps the last good copy, and `run_log.json` records what happened.
- Publishing is safe to repeat: an unchanged page is skipped, and a changed one is updated.

## Limits

- The check confirms each number exists in the facts, not that it sits next to the right label. A swapped pair of true numbers would pass.
- Publishing is a dry run. Nothing is sent to Confluence yet.
- One company. Hasbro's GLEIF records are a subset of its real subsidiaries: GLEIF only covers entities that have an LEI and reported a parent.

## Next

- Make the agent cite the fact key behind each number, so the check can verify the label too.
- Live publishing to Confluence Cloud, with the API token kept in the system keychain, and a refusal to overwrite pages a person edited after the last sync.
- `wiki_to_md`: pull pages back from Confluence into Markdown.
- Run the skill from a script so the AI cost and latency of each run are logged.