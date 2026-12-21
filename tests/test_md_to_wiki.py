"""Tests for md_to_wiki.py: conversion, placement and refusals."""
import json
import os
import sys

import pytest

REPO = os.path.join(os.path.dirname(__file__), "..")
sys.path.insert(0, os.path.join(REPO, "cli"))
sys.path.insert(0, os.path.join(REPO, "scripts"))
import check  # noqa: E402
import md_to_wiki  # noqa: E402

TEMPLATE = os.path.join(REPO, ".github", "skills", "technical-documentation",
                        "templates", "data-quality-report.md")


@pytest.fixture
def repo(tmp_path, monkeypatch):
    (tmp_path / "facts.json").write_text(json.dumps({"subsidiary_count": 26}))
    (tmp_path / "run_log.json").write_text(json.dumps({"status": "success"}))
    monkeypatch.setattr(check, "FACTS_FILE", str(tmp_path / "facts.json"))
    monkeypatch.setattr(check, "LOG_FILE", str(tmp_path / "run_log.json"))
    monkeypatch.setattr(md_to_wiki, "BUILD_DIR", str(tmp_path / "build"))
    monkeypatch.setattr(md_to_wiki, "STATE_FILE", str(tmp_path / "publish_state.json"))
    return tmp_path


def make_doc(repo, *replacements):
    with open(TEMPLATE) as f:
        text = f.read()
    for old, new in replacements:
        text = text.replace(old, new)
    path = repo / "data-quality-report.md"
    path.write_text(text)
    return str(path)


def test_converts_headings_tables_lists_and_inline():
    storage = md_to_wiki.md_to_storage(
        "<!-- source: facts -->\n## Data\n\n| A | B |\n|---|---|\n| 1 & 2 | `x<y` |\n\n"
        "1. **Fetch** the data\n2. _Save_ it\n\nPlain text.\n")
    assert "<!--" not in storage
    assert "<h2>Data</h2>" in storage
    assert "<th>A</th>" in storage and "<td>1 &amp; 2</td>" in storage
    assert "<code>x&lt;y</code>" in storage
    assert "<ol><li><strong>Fetch</strong> the data</li>" in storage.replace("\n", "")
    assert "<em>Save</em>" in storage
    assert "<p>Plain text.</p>" in storage


def test_code_block_becomes_code_macro():
    storage = md_to_wiki.md_to_storage("```\npython3 scripts/check.py\n```\n")
    assert 'ac:name="code"' in storage and "<![CDATA[python3 scripts/check.py]]>" in storage


def test_good_draft_is_planned_as_create(repo):
    p = md_to_wiki.plan(make_doc(repo), {})
    assert p["refusals"] == []
    assert p["action"] == "create"
    assert p["target"] == "DATA > Data Quality Reports"


def test_unchanged_doc_is_skipped_and_changed_doc_is_updated(repo):
    doc = make_doc(repo)
    first = md_to_wiki.plan(doc, {})
    state = {first["title"]: {"content_hash": first["content_hash"]}}
    assert md_to_wiki.plan(doc, state)["action"].startswith("skip")
    doc = make_doc(repo, ("Are the key fields filled in?", "Are key fields filled in?"))
    assert md_to_wiki.plan(doc, state)["action"] == "update"


def test_disallowed_space_is_refused(repo):
    p = md_to_wiki.plan(make_doc(repo, ("space: DATA", "space: HR")), {})
    assert p["action"] == "refuse"
    assert any("'HR' is not allowed" in r for r in p["refusals"])


def test_failing_check_is_refused(repo):
    p = md_to_wiki.plan(make_doc(repo, ("status: draft", "status: approved")), {})
    assert p["action"] == "refuse"
    assert any("approved_by is empty" in r for r in p["refusals"])


def test_dry_run_changes_nothing_but_previews(repo):
    doc = make_doc(repo)
    assert md_to_wiki.main([doc]) == 0
    assert not (repo / "publish_state.json").exists()
    assert (repo / "build" / "data-quality-report.xhtml").exists()


def test_citations_become_plain_numbers():
    storage = md_to_wiki.md_to_storage("| Lapsed | {9:lapsed_registration_count} |\n|---|---|\n")
    assert "9" in storage and "lapsed_registration_count" not in storage
