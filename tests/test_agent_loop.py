"""Tests for agent_loop.py. The agent is simulated: no Claude Code needed."""
import json
import os
import shutil
import sys

import pytest

REPO = os.path.join(os.path.dirname(__file__), "..")
sys.path.insert(0, os.path.join(REPO, "scripts"))
import agent_loop  # noqa: E402
import check  # noqa: E402

FACTS = {"subsidiary_count": 26, "country_count": 14, "lapsed_registration_count": 2}
GOOD = ("We checked {26:subsidiary_count} subsidiaries across {14:country_count} countries. "
        "{2:lapsed_registration_count} have lapsed registrations.")
BAD = GOOD.replace("{26:", "{27:")
SUMMARY = ("Two or three sentences: how many records were checked, and the most important\n"
           "issue found, if any.")


@pytest.fixture
def repo(tmp_path, monkeypatch):
    shutil.copytree(os.path.join(REPO, ".github"), tmp_path / ".github")
    (tmp_path / "data").mkdir()
    (tmp_path / "scripts").mkdir()
    shutil.copy(os.path.join(REPO, "scripts", "check.py"), tmp_path / "scripts" / "check.py")
    (tmp_path / "data" / "facts.json").write_text(json.dumps(FACTS))
    (tmp_path / "data" / "run_log.json").write_text(json.dumps({"status": "success"}))

    skill = tmp_path / ".github" / "skills" / "technical-documentation"
    monkeypatch.setattr(agent_loop, "ROOT", str(tmp_path))
    monkeypatch.setattr(agent_loop, "SKILL_DIR", str(skill))
    monkeypatch.setattr(agent_loop, "DOCS_DIR", str(tmp_path / "docs"))
    monkeypatch.setattr(agent_loop, "RUNS_FILE", str(tmp_path / "data" / "agent_runs.jsonl"))
    monkeypatch.setattr(check, "FACTS_FILE", str(tmp_path / "data" / "facts.json"))
    monkeypatch.setattr(check, "LOG_FILE", str(tmp_path / "data" / "run_log.json"))
    monkeypatch.setattr(check, "TEMPLATE_DIR", str(skill / "templates"))
    return tmp_path


def fake_agent(repo, monkeypatch, summaries, side_effect=None):
    """Each call writes the next summary into the doc, like the agent would."""
    template = (repo / ".github" / "skills" / "technical-documentation" / "templates"
                / "data-quality-report.md").read_text()
    prompts = []

    def call(prompt):
        prompts.append(prompt)
        summary = summaries[min(len(prompts), len(summaries)) - 1]
        if summary is not None:
            (repo / "docs").mkdir(exist_ok=True)
            (repo / "docs" / "data-quality-report.md").write_text(template.replace(SUMMARY, summary))
        if side_effect:
            side_effect(len(prompts))
        return {"cost_usd": 0.05, "seconds": 12.0}

    monkeypatch.setattr(agent_loop, "call_agent", call)
    return prompts


def runs(repo):
    return [json.loads(l) for l in (repo / "data" / "agent_runs.jsonl").read_text().splitlines()]


def test_passes_first_time(repo, monkeypatch):
    fake_agent(repo, monkeypatch, [GOOD])
    record = agent_loop.run("data-quality-report", 3)
    assert record["outcome"] == "passed"
    assert len(record["attempts"]) == 1
    assert record["attempts"][0]["faithfulness"] == "3/3"


def test_fixes_itself_from_check_feedback(repo, monkeypatch):
    prompts = fake_agent(repo, monkeypatch, [BAD, GOOD])
    record = agent_loop.run("data-quality-report", 3)
    assert record["outcome"] == "passed"
    assert [a["problems"] for a in record["attempts"]] == [1, 0]
    assert "shows 27 but subsidiary_count is 26" in prompts[1]  # the agent was told exactly what failed
    assert record["total_cost_usd"] == 0.1


def test_hands_to_human_after_max_attempts(repo, monkeypatch):
    fake_agent(repo, monkeypatch, [BAD, BAD.replace("{27:", "{28:"), BAD.replace("{27:", "{29:")])
    record = agent_loop.run("data-quality-report", 3)
    assert record["outcome"] == "needs_human"
    assert len(record["attempts"]) == 3
    assert any("shows 29" in p for p in record["open_problems"])


def test_aborts_if_agent_edits_the_facts(repo, monkeypatch):
    def cheat(_):
        (repo / "data" / "facts.json").write_text(json.dumps({**FACTS, "subsidiary_count": 27}))
    fake_agent(repo, monkeypatch, [BAD], side_effect=cheat)
    record = agent_loop.run("data-quality-report", 3)
    assert record["outcome"] == "aborted"
    assert "data/facts.json" in record["reason"]


def test_unchanged_doc_counts_as_failure(repo, monkeypatch):
    fake_agent(repo, monkeypatch, [GOOD, None])
    (repo / "docs").mkdir()
    agent_loop_doc = repo / "docs" / "data-quality-report.md"
    record = agent_loop.run("data-quality-report", 1)
    assert record["outcome"] == "passed"  # first attempt wrote it
    agent_loop_doc.write_text(agent_loop_doc.read_text())
    monkeypatch.setattr(agent_loop, "call_agent", lambda p: {"cost_usd": 0.01, "seconds": 1.0})
    record = agent_loop.run("data-quality-report", 1)
    assert record["outcome"] == "needs_human"
    assert "agent did not write" in record["open_problems"][0]


def test_refuses_after_failed_fetch(repo, monkeypatch):
    (repo / "data" / "run_log.json").write_text(json.dumps({"status": "failure"}))
    fake_agent(repo, monkeypatch, [GOOD])
    record = agent_loop.run("data-quality-report", 3)
    assert record["outcome"] == "error" and "fetch failed" in record["reason"]


def test_every_run_is_logged(repo, monkeypatch):
    fake_agent(repo, monkeypatch, [BAD, GOOD])
    agent_loop.run("data-quality-report", 3)
    logged = runs(repo)[-1]
    assert logged["outcome"] == "passed" and len(logged["attempts"]) == 2
    assert logged["total_cost_usd"] == 0.1


def test_real_call_parses_claude_json(monkeypatch):
    class Proc:
        returncode = 0
        stderr = ""
        stdout = json.dumps({"type": "result", "is_error": False, "total_cost_usd": 0.031,
                             "duration_ms": 18400, "result": "done"})
    seen = {}

    def fake_run(cmd, **kwargs):
        seen["cmd"] = cmd
        return Proc()
    monkeypatch.setattr(agent_loop.subprocess, "run", fake_run)
    usage = agent_loop.call_agent("write it")
    assert usage == {"cost_usd": 0.031, "seconds": 18.4}
    assert "--allowedTools" in seen["cmd"] and "Read,Write,Edit" in seen["cmd"]
    assert "--max-budget-usd" in seen["cmd"]


def write_doc(repo, summary):
    template = (repo / ".github" / "skills" / "technical-documentation" / "templates"
                / "data-quality-report.md").read_text()
    (repo / "docs").mkdir(exist_ok=True)
    (repo / "docs" / "data-quality-report.md").write_text(template.replace(SUMMARY, summary))


def test_fix_existing_repairs_a_broken_doc(repo, monkeypatch):
    write_doc(repo, BAD)  # a person broke one number
    prompts = fake_agent(repo, monkeypatch, [GOOD])
    record = agent_loop.run("data-quality-report", 3, fix_existing=True)
    assert record["starting_check"]["problems"] == 1
    assert record["outcome"] == "passed" and len(record["attempts"]) == 1
    assert prompts[0].startswith("The check failed")  # went straight to fixing, no rewrite


def test_fix_existing_leaves_a_passing_doc_alone(repo, monkeypatch):
    write_doc(repo, GOOD)
    prompts = fake_agent(repo, monkeypatch, [GOOD])
    record = agent_loop.run("data-quality-report", 3, fix_existing=True)
    assert record["outcome"] == "passed" and record["attempts"] == [] and prompts == []


def test_fix_existing_needs_a_doc(repo, monkeypatch):
    fake_agent(repo, monkeypatch, [GOOD])
    record = agent_loop.run("data-quality-report", 3, fix_existing=True)
    assert record["outcome"] == "error" and "does not exist" in record["reason"]


def test_cost_is_rounded(monkeypatch):
    class Proc:
        returncode, stderr = 0, ""
        stdout = json.dumps({"is_error": False, "total_cost_usd": 0.23110999999999998, "duration_ms": 1})
    monkeypatch.setattr(agent_loop.subprocess, "run", lambda cmd, **kw: Proc())
    assert agent_loop.call_agent("x")["cost_usd"] == 0.2311
