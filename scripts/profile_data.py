"""Count facts about the Hasbro GLEIF data and save them to data/facts.json.

facts.json is the source of truth: generated docs may only use numbers from it
(or from run_log.json). This script refuses to run on a failed fetch, so stale
or partial data never becomes "facts".
"""
import json
import os
import sys
from collections import Counter

DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "data")
DATA_FILE = os.path.join(DATA_DIR, "hasbro_gleif.json")
LOG_FILE = os.path.join(DATA_DIR, "run_log.json")
FACTS_FILE = os.path.join(DATA_DIR, "facts.json")

# Fields a data quality report should check for missing values.
KEY_FIELDS = {
    "legal_name": lambda a: a["entity"]["legalName"]["name"],
    "jurisdiction": lambda a: a["entity"]["jurisdiction"],
    "legal_form": lambda a: a["entity"]["legalForm"]["id"],
    "legal_address_country": lambda a: a["entity"]["legalAddress"]["country"],
    "headquarters_country": lambda a: a["entity"]["headquartersAddress"]["country"],
}


def safe_get(getter, attrs):
    try:
        value = getter(attrs)
    except (KeyError, TypeError):
        return None
    return value or None


def profile(data):
    parent = data["parent"]["attributes"]
    children = [c["attributes"] for c in data["children"]]

    leis = [c["lei"] for c in children]
    names = [safe_get(KEY_FIELDS["legal_name"], c) for c in children]
    countries = Counter(safe_get(KEY_FIELDS["legal_address_country"], c) for c in children)
    jurisdictions = Counter(safe_get(KEY_FIELDS["jurisdiction"], c) for c in children)
    entity_status = Counter(c["entity"]["status"] for c in children)
    registration_status = Counter(c["registration"]["status"] for c in children)
    corroboration = Counter(c["registration"]["corroborationLevel"] for c in children)

    missing = {
        field: sum(1 for c in children if safe_get(getter, c) is None)
        for field, getter in KEY_FIELDS.items()
    }

    return {
        "parent_lei": parent["lei"],
        "parent_name": parent["entity"]["legalName"]["name"],
        "golden_copy_date": data.get("golden_copy_date"),
        "fetched_at": data.get("fetched_at"),
        "subsidiary_count": len(children),
        "country_count": len([c for c in countries if c]),
        "jurisdiction_count": len([j for j in jurisdictions if j]),
        "subsidiaries_by_country": dict(countries.most_common()),
        "entity_status_counts": dict(entity_status),
        "registration_status_counts": dict(registration_status),
        "lapsed_registration_count": registration_status.get("LAPSED", 0),
        "corroboration_level_counts": dict(corroboration),
        "missing_values": missing,
        "duplicate_lei_count": len(leis) - len(set(leis)),
        "duplicate_name_count": len(names) - len(set(names)),
    }


def main():
    with open(LOG_FILE) as f:
        log = json.load(f)
    if log.get("status") != "success":
        print(f"Refusing to profile: last fetch status is {log.get('status')!r} "
              f"({log.get('error', 'no error recorded')}). Rerun fetch_gleif.py first.",
              file=sys.stderr)
        return 1

    with open(DATA_FILE) as f:
        facts = profile(json.load(f))

    tmp_path = FACTS_FILE + ".tmp"
    with open(tmp_path, "w") as f:
        json.dump(facts, f, indent=2)
    os.replace(tmp_path, FACTS_FILE)

    print(json.dumps(facts, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())