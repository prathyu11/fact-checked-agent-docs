"""Check a generated doc before it goes anywhere.

Usage: python3 scripts/check.py docs/data-quality-report.md

Checks:
1. Faithfulness: in facts sections, every number must be cited, like
   {9:lapsed_registration_count}, and the cited fact must have that exact value.
   In draft sections an uncited number is allowed if it exists in the facts.
2. Structure: every section in the template is present, with the same owner.
3. Approval: an approved doc needs approved_by, and its human-owned sections
   must be filled in.

Prints a faithfulness score and exits 1 if any check fails.
"""
import json
import os
import re
import sys

ROOT = os.path.join(os.path.dirname(__file__), "..")
FACTS_FILE = os.path.join(ROOT, "data", "facts.json")
LOG_FILE = os.path.join(ROOT, "data", "run_log.json")
TEMPLATE_DIR = os.path.join(ROOT, ".github", "skills", "technical-documentation", "templates")

PLACEHOLDER = "_To be completed by the reviewer._"
VALID_STATUS = {"draft", "in-review", "approved"}

# A number standing on its own: "26", "1,234", "4.5". Not digits inside an ID
# like 549300NUB6D2R1ITYR45, and not the 12 in a date like 2026-12-13.
NUMBER = re.compile(r"(?<![\w.\-])\d[\d,]*(?:\.\d+)?(?![\w])")
MARKER = re.compile(r"<!--\s*source:\s*(facts|draft|human)\s*-->")
LIST_PREFIX = re.compile(r"^\s*\d+\.\s")
# Dates and times like 2026-12-13 or 2026-12-14T01:06:45Z are not counts.
DATE = re.compile(r"\d{4}-\d{2}-\d{2}(?:T[\d:.]+(?:Z|[+-]\d{2}:\d{2})?)?")

# A cited number looks like {9:lapsed_registration_count}.
# Left of the colon: the number the reader sees.
# Right of the colon: the name of the fact it came from.
# Dots reach inside a group: {0:missing_values.legal_name}
CITATION = re.compile(r"\{(\d[\d,]*(?:\.\d+)?):([\w.]+)\}")


def lookup(key, sources):
    """Find a fact by name, like "missing_values.legal_name".

    Looks in each source in turn (facts.json, then run_log.json).
    Returns None if no source has it.
    """
    for source in sources:
        value = source
        for part in key.split("."):          # walk one level per dot
            if isinstance(value, dict) and part in value:
                value = value[part]
            else:
                value = None
                break
        if value is not None:
            return value
    return None


def numbers_in(text):
    found = set()
    for line in text.splitlines():
        line = LIST_PREFIX.sub("", line)  # "1. Fetch" is a list, not a claim
        line = DATE.sub("", line)
        for match in NUMBER.findall(line):
            found.add(match.replace(",", "").rstrip("."))
    return found


def numbers_in_json(obj):
    if isinstance(obj, dict):
        return set().union(*(numbers_in_json(v) for v in obj.values())) if obj else set()
    if isinstance(obj, list):
        return set().union(*(numbers_in_json(v) for v in obj)) if obj else set()
    if isinstance(obj, bool) or obj is None:
        return set()
    return numbers_in(str(obj))


def split_front_matter(text):
    if not text.startswith("---"):
        return {}, text
    _, front, body = text.split("---", 2)
    meta = {}
    for line in front.strip().splitlines():
        if ":" in line:
            key, value = line.split(":", 1)
            meta[key.strip()] = value.strip().strip('"')
    return meta, body


def sections(body):
    """Return [(owner, heading, text)] for each marked section."""
    parts = MARKER.split(body)
    result = []
    for owner, text in zip(parts[1::2], parts[2::2]):
        heading = next((l.strip() for l in text.splitlines() if l.startswith("#")), "")
        result.append((owner, heading, text))
    return result


def check(doc_path):
    with open(doc_path) as f:
        meta, body = split_front_matter(f.read())
    problems, warnings = [], []

    template_path = os.path.join(TEMPLATE_DIR, f"{meta.get('doc_type', '')}.md")
    if not os.path.exists(template_path):
        return [f"unknown doc_type {meta.get('doc_type')!r}: no template at {template_path}"], [], 0, 0
    with open(template_path) as f:
        _, template_body = split_front_matter(f.read())

    with open(FACTS_FILE) as f:
        facts = json.load(f)
    with open(LOG_FILE) as f:
        log = json.load(f)
    sources = [facts, log]
    allowed = numbers_in_json(facts) | numbers_in_json(log)
    template_numbers = numbers_in(template_body)

    # 1. Faithfulness
    doc_sections = sections(body)
    checked = verified = 0
    for owner, heading, text in doc_sections:
        if owner == "human":
            continue
        for line in text.splitlines():
            # Each cited number: does the fact it names really have that value?
            # This catches a true number under the wrong label, e.g. two numbers swapped.
            for shown, key in CITATION.findall(line):
                checked += 1
                actual = lookup(key, sources)
                if actual is None:
                    problems.append(f"{heading}: cites {key!r}, which is not a fact -> {line.strip()}")
                elif str(actual) != shown.replace(",", ""):
                    problems.append(f"{heading}: shows {shown} but {key} is {actual} -> {line.strip()}")
                else:
                    verified += 1

            # Any number left after removing citations has no source attached.
            for number in numbers_in(CITATION.sub("", line)):
                if number in template_numbers:
                    continue  # words copied from the template, not a claim
                checked += 1
                if owner == "draft" and number in allowed:
                    verified += 1  # drafts get a person's review, so "it exists" is enough
                else:
                    problems.append(f"{heading}: {number!r} has no citation like {{{number}:fact_name}} -> {line.strip()}")

    # 2. Structure
    expected = [(o, h) for o, h, _ in sections(template_body)]
    actual = [(o, h) for o, h, _ in doc_sections]
    for item in expected:
        if item not in actual:
            problems.append(f"missing section {item[1]!r} (owner: {item[0]})")

    # 3. Approval
    status = meta.get("status", "")
    if status not in VALID_STATUS:
        problems.append(f"status {status!r} is not one of {sorted(VALID_STATUS)}")
    human_sections = [(h, t) for o, h, t in doc_sections if o == "human"]
    if status == "approved":
        if not meta.get("approved_by"):
            problems.append("status is approved but approved_by is empty")
        for heading, text in human_sections:
            if PLACEHOLDER in text:
                problems.append(f"status is approved but {heading!r} is still unfilled")
    else:
        for heading, text in human_sections:
            if PLACEHOLDER not in text:
                warnings.append(f"{heading!r} is human-owned but already has content; confirm a person wrote it")

    return problems, warnings, checked, verified


def main():
    if len(sys.argv) != 2:
        print(__doc__)
        return 2
    problems, warnings, checked, verified = check(sys.argv[1])
    score = f"{verified}/{checked}" + (f" ({verified / checked:.0%})" if checked else "")
    print(f"Faithfulness: {score} numbers verified")
    for w in warnings:
        print(f"WARN  {w}")
    for p in problems:
        print(f"FAIL  {p}")
    print("PASS" if not problems else f"{len(problems)} problem(s) found")
    return 0 if not problems else 1


if __name__ == "__main__":
    sys.exit(main())