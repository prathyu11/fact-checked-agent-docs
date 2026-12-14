"""Tests for profile_data.py using small records shaped like real GLEIF lei-records."""
import json
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
import profile_data as gleif_profile  # noqa: E402


def record(lei, name, jurisdiction, country, reg_status="ISSUED", legal_form="ABCD"):
    return {"attributes": {
        "lei": lei,
        "entity": {
            "legalName": {"name": name},
            "jurisdiction": jurisdiction,
            "legalForm": {"id": legal_form},
            "legalAddress": {"country": country},
            "headquartersAddress": {"country": country},
            "status": "ACTIVE",
        },
        "registration": {"status": reg_status, "corroborationLevel": "FULLY_CORROBORATED"},
    }}


DATA = {
    "fetched_at": "2026-12-13T23:00:00Z",
    "golden_copy_date": "2026-12-13T08:00:00Z",
    "parent": record("549300NUB6D2R1ITYR45", "HASBRO, INC.", "US-RI", "US"),
    "children": [
        record("L1", "HASBRO U.K. LIMITED", "GB", "GB"),
        record("L2", "HASBRO B.V.", "NL", "NL"),
        record("L3", "HASBRO EUROPEAN TRADING B.V.", "NL", "NL", reg_status="LAPSED"),
        record("L4", "WIZARDS OF THE COAST LLC", "US-DE", "US", legal_form=None),
    ],
}


def test_counts():
    facts = gleif_profile.profile(DATA)
    assert facts["parent_name"] == "HASBRO, INC."
    assert facts["subsidiary_count"] == 4
    assert facts["country_count"] == 3
    assert facts["jurisdiction_count"] == 3
    assert facts["subsidiaries_by_country"] == {"NL": 2, "GB": 1, "US": 1}
    assert facts["lapsed_registration_count"] == 1
    assert facts["missing_values"]["legal_form"] == 1
    assert facts["duplicate_lei_count"] == 0


@pytest.fixture
def repo(tmp_path, monkeypatch):
    monkeypatch.setattr(gleif_profile, "DATA_FILE", str(tmp_path / "hasbro_gleif.json"))
    monkeypatch.setattr(gleif_profile, "LOG_FILE", str(tmp_path / "run_log.json"))
    monkeypatch.setattr(gleif_profile, "FACTS_FILE", str(tmp_path / "facts.json"))
    (tmp_path / "hasbro_gleif.json").write_text(json.dumps(DATA))
    return tmp_path


def test_refuses_after_failed_fetch(repo):
    (repo / "run_log.json").write_text('{"status": "failure", "error": "HTTP 503"}')
    assert gleif_profile.main() == 1
    assert not (repo / "facts.json").exists()


def test_writes_facts_after_good_fetch(repo):
    (repo / "run_log.json").write_text('{"status": "success"}')
    assert gleif_profile.main() == 0
    assert json.loads((repo / "facts.json").read_text())["subsidiary_count"] == 4
