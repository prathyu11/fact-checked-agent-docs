"""Tests for check.py: a correct doc passes; a wrong, uncited or mislabeled number fails; so does a fake approval."""
import json
import os
import shutil
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
import check  # noqa: E402

REPO = os.path.join(os.path.dirname(__file__), "..")
TEMPLATES = os.path.join(REPO, ".github", "skills", "technical-documentation", "templates")

FACTS = {"subsidiary_count": 26, "country_count": 14, "lapsed_registration_count": 2,
         "registration_status_counts": {"ISSUED": 24, "LAPSED": 2},
         "golden_copy_date": "2026-12-13T08:00:00Z"}
LOG = {"status": "success", "api_calls": 2, "retries": 0, "duration_seconds": 1.42}


@pytest.fixture
def repo(tmp_path, monkeypatch):
    (tmp_path / "facts.json").write_text(json.dumps(FACTS))
    (tmp_path / "run_log.json").write_text(json.dumps(LOG))
    monkeypatch.setattr(check, "FACTS_FILE", str(tmp_path / "facts.json"))
    monkeypatch.setattr(check, "LOG_FILE", str(tmp_path / "run_log.json"))
    return tmp_path


def make_doc(repo, replacements=(), front=None):
    """Start from the real template and fill it like the agent would."""
    with open(os.path.join(TEMPLATES, "data-quality-report.md")) as f:
        text = f.read()
    text = text.replace(
        "Two or three sentences: how many records were checked, and the most important\nissue found, if any.",
        "We checked {26:subsidiary_count} subsidiaries across {14:country_count} countries. "
        "{2:lapsed_registration_count} have lapsed registrations.")
    for old, new in replacements:
        text = text.replace(old, new)
    path = repo / "doc.md"
    path.write_text(text)
    return str(path)


def test_correct_doc_passes(repo):
    problems, warnings, checked, verified = check.check(make_doc(repo))
    assert problems == []
    assert checked == verified == 3


def test_wrong_number_fails(repo):
    doc = make_doc(repo, [("{26:subsidiary_count}", "{27:subsidiary_count}")])
    problems, _, checked, verified = check.check(doc)
    assert any("shows 27 but subsidiary_count is 26" in p for p in problems)
    assert verified == checked - 1


def test_true_number_with_wrong_label_fails(repo):
    # 14 is a real fact (country_count), but not the subsidiary count.
    # The old check passed this; citing the fact name catches it.
    doc = make_doc(repo, [("{26:subsidiary_count}", "{14:subsidiary_count}")])
    problems, _, _, _ = check.check(doc)
    assert any("shows 14 but subsidiary_count is 26" in p for p in problems)


def test_nested_fact_passes(repo):
    doc = make_doc(repo, [("{2:lapsed_registration_count} have",
                           "{2:registration_status_counts.LAPSED} have")])
    problems, _, _, _ = check.check(doc)
    assert problems == []


def test_unknown_fact_fails(repo):
    doc = make_doc(repo, [("{26:subsidiary_count}", "{26:made_up_fact}")])
    problems, _, _, _ = check.check(doc)
    assert any("'made_up_fact', which is not a fact" in p for p in problems)


def test_uncited_number_fails(repo):
    # 26 is true, but it has no citation, so nobody can tell where it came from.
    doc = make_doc(repo, [("{26:subsidiary_count}", "26")])
    problems, _, _, _ = check.check(doc)
    assert any("'26' has no citation" in p for p in problems)


def test_ids_and_dates_are_not_claims(repo):
    doc = make_doc(repo, [("We checked", "Data as of 2026-12-13. Parent LEI 549300NUB6D2R1ITYR45. We checked")])
    problems, _, _, _ = check.check(doc)
    assert problems == []


def test_approved_without_approver_fails(repo):
    doc = make_doc(repo, [("status: draft", "status: approved")])
    problems, _, _, _ = check.check(doc)
    assert "status is approved but approved_by is empty" in problems
    assert any("Sign-off" in p and "unfilled" in p for p in problems)


def test_missing_section_fails(repo):
    doc = make_doc(repo, [("<!-- source: facts -->\n## Uniqueness", "## Uniqueness")])
    problems, _, _, _ = check.check(doc)
    assert any("missing section '## Uniqueness'" in p for p in problems)


def test_agent_filling_human_section_warns(repo):
    doc = make_doc(repo, [(check.PLACEHOLDER, "Looks good to me.")])
    _, warnings, _, _ = check.check(doc)
    assert any("Sign-off" in w for w in warnings)
