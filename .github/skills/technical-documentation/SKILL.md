---
name: technical-documentation
description: >
  Writes standard technical documents for a dataset or data pipeline using
  fixed templates: engineering reviews and data quality reports. Use when
  asked to write docs, write documentation, draft an engineering review, or
  produce a data quality report. Every number must come from data/facts.json
  or data/run_log.json. Do not use for READMEs, code comments, docstrings
  or changelogs.
---

# Technical documentation

## Supported document types

| Request | Template | Output file |
|---|---|---|
| Engineering review, design review | `templates/engineering-review.md` | `docs/engineering-review.md` |
| Data quality report, DQ report | `templates/data-quality-report.md` | `docs/data-quality-report.md` |

If asked for any other document type (runbook, design doc, release notes),
do not improvise one. Say which two types are supported and ask which to use.

## Before writing

1. Read `data/run_log.json`. If `status` is not `success`, stop. Tell the user
   the last fetch failed and to rerun `scripts/fetch_gleif.py`.
2. Read `data/facts.json`. This is the only source of numbers.
3. Copy the template exactly: keep its front matter, headings, section markers
   and order.

## Rules

- **Numbers:** write every number with the fact it came from, like
  `{9:lapsed_registration_count}`. Use the fact's exact name from
  `data/facts.json` or `data/run_log.json`, with dots for nested facts:
  `{0:missing_values.legal_name}`, `{17:registration_status_counts.ISSUED}`.
  The value must match the fact exactly. Do not round, add up, or work out
  new numbers such as percentages. If a number you want is not there, leave it
  out and note what is missing in Open questions.
- **Section owners:** each section starts with a marker.
  - `<!-- source: facts -->` sections: write them in full from the data.
  - `<!-- source: draft -->` sections: write a draft for a person to review.
  - `<!-- source: human -->` sections: do not write them. Leave the line
    `_To be completed by the reviewer._`
- **Approval:** always set `status: draft`. Never fill `approved_by`. Only a
  person approves a document.
- **Style:** plain business language. Short sentences. Explain technical terms
  the first time you use them (for example, "LEI, the global ID for a legal
  entity"). No em dashes.
- **Do not invent** entities, countries, risks or causes that the data does not
  support. If you are unsure, say so in Open questions.

## After writing

Tell the user to run `python3 scripts/check.py docs/<file>.md` to verify every
number before the document goes anywhere.