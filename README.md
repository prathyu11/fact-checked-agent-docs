# fact-checked-agent-docs

An AI agent writes technical documents from profiled data, checks every number in them against measured facts, fixes its own mistakes, and only documents that pass can be published to Confluence.

The example dataset is Hasbro's corporate hierarchy from [GLEIF](https://www.gleif.org), the free public registry of legal entities.

## Why

AI-written documentation reads well and is often wrong in small ways: a count off by one, a number from the wrong table. People trust it because it sounds sure. Here the agent may only use numbers that code measured, and a check it cannot argue with grades every document before it goes anywhere.

## How it works

```
GLEIF API ──► fetch_gleif.py ──► data/hasbro_gleif.json + run_log.json
                                          │
                               profile_data.py ──► data/facts.json
                                          │
         ┌──────────────── agent_loop.py ─┴──────────────────┐
         │  agent writes doc (technical-documentation skill)  │
         │            ▼                                       │
         │  check.py grades it ── FAIL lines ──► agent fixes  │
         │            ▼                                       │
         │  PASS, or needs_human after 3 attempts             │
         └───────────────────────┬────────────────────────────┘
                                 ▼
                    md_to_wiki.py ──► Confluence page plan (dry run)
```

1. **Fetch** Hasbro's LEI record and all its subsidiaries from the GLEIF API.
2. **Profile** the data: counts, countries, missing values, lapsed registrations, duplicates. The results go to `facts.json`, the only source of numbers the agent may use.
3. **Write, check, fix.** The agent (Claude Code, run headless) writes a document with the `technical-documentation` skill. `check.py` grades it. Any failures go back to the agent as its next prompt, and it fixes exactly those. The loop stops when the document passes, or after three attempts, when it is handed to a person.
4. **Publish** (dry run): each document's front matter decides where its page goes. The tool prints the plan and a preview of the converted page.

The skill has two templates, an engineering review and a data quality report. Each section is marked as written from facts, drafted for a reviewer, or owned by a person.

## Run it

```bash
python3 scripts/fetch_gleif.py
python3 scripts/profile_data.py
python3 scripts/agent_loop.py data-quality-report
python3 scripts/agent_loop.py engineering-review
python3 scripts/md_to_wiki.py docs/*.md
python3 -m pytest -q tests/
```

To repair a document after someone edited it, without rewriting it:

```bash
python3 scripts/agent_loop.py data-quality-report --fix-existing
```

Needs Python 3 and the [Claude Code](https://code.claude.com) CLI, signed in. No Python packages are needed except `pytest` for the tests. The skill also works by hand from VS Code chat: ask it to "write the data quality report", then run `check.py` yourself.

## Evals

Every agent run is logged to `data/agent_runs.jsonl`, per attempt.

| Metric | How it is measured | Example run (Dec 2026) |
|---|---|---|
| Faithfulness | Numbers in agent-written sections verified against `facts.json` and `run_log.json` | 44/44 (data quality report), 20/20 (engineering review) |
| Latency | Agent time per attempt, from Claude Code | 29 s, 27 s |
| Cost per run | Agent cost per attempt, from Claude Code | $0.23, $0.22 |
| Attempts to pass | Loop log | 1, 1 |

The agent writes a different document each run. The check is what stays the same.

## Guardrails

- **The agent cannot cheat the check.** Before each attempt the loop fingerprints the facts, the run log, the check and the skill. If the agent changes any of them, the run aborts.
- **Limited tools and budget.** The agent can only read and edit files: no commands, no publishing. Each attempt has a spending cap, and the loop stops after three attempts.
- **Approval stays human.** The agent always writes `status: draft` and never fills `approved_by`. An approved document without an approver, or with a reviewer's section still empty, fails the check.
- **Publishing** refuses any document that fails the check, only targets allowed Confluence spaces, and has no delete code.
- **No stale facts.** Profiling and the agent loop refuse to run if the last fetch failed.

## Failure recovery

- The fetch retries temporary errors with backoff and stops at once on permanent ones such as a wrong LEI.
- Data files are written all or nothing. A failed run keeps the last good copy, and `run_log.json` records what happened.
- An agent error, a timeout or a doc the agent did not change is recorded as a failed attempt, never as a pass.
- Publishing is safe to repeat: an unchanged page is skipped, and a changed one is updated.

## Limits

- The check confirms each number exists in the facts, not that it sits next to the right label. A swapped pair of true numbers would pass.
- The guard covers the files the check depends on. It does not stop the agent creating other new files; `git status` shows them.
- Publishing is a dry run. Nothing is sent to Confluence yet.
- One company. Hasbro's GLEIF records are a subset of its real subsidiaries: GLEIF only covers entities that have an LEI and reported a parent.

## Roadmap

- ✅ Run the skill from a script so the AI cost and latency of each run are logged
- ✅ Close the loop: the agent reads the check's failures and fixes its own document
- ⬜ Make the agent cite the fact key behind each number, so the check can verify the label too
- ⬜ Live publishing to Confluence Cloud, with the API token kept in the system keychain, and a refusal to overwrite pages a person edited after the last sync
- ⬜ `wiki_to_md`: pull pages back from Confluence into Markdown

## Copyright

© 2026 Prathyusha Kodumagulla. All rights reserved. This code is shared for viewing only. No licence is granted to use, copy, modify or distribute it.