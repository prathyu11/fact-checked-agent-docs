"""Closed loop: the agent writes a doc, the check grades it, the agent fixes it.

Usage: python3 scripts/agent_loop.py data-quality-report
       python3 scripts/agent_loop.py engineering-review --max-attempts 3
       python3 scripts/agent_loop.py data-quality-report --fix-existing

--fix-existing checks the doc already in docs/ and sends the agent only what
fails, for example after a person edited it. Nothing is rewritten if it passes.

Each attempt:
1. The agent (Claude Code, headless) writes or fixes docs/<doc_type>.md using
   the technical-documentation skill. It may only read and edit files.
2. check.py grades the doc. Any FAIL lines go back to the agent as the next
   prompt, so it fixes exactly what is wrong.
3. Stop when the doc passes, or after --max-attempts. A doc that never passes
   is left as a draft and marked needs_human.

Guardrails:
- The agent cannot run commands or publish: its tools are Read, Write and Edit.
- Each attempt has a spending cap (--max-budget-usd).
- The agent may only change its own doc. If it touches the facts, the run log,
  the check or the skill (for example, to make the check pass), the run aborts.
- An attempt that leaves the doc unchanged counts as a failure.

Every run is appended to data/agent_runs.jsonl: attempts, cost, time and
faithfulness per attempt, and the outcome.
"""
import argparse
import glob
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import check  # noqa: E402

SKILL_DIR = os.path.join(ROOT, ".github", "skills", "technical-documentation")
DOCS_DIR = os.path.join(ROOT, "docs")
RUNS_FILE = os.path.join(ROOT, "data", "agent_runs.jsonl")
DOC_TYPES = ["data-quality-report", "engineering-review"]

MAX_BUDGET_USD_PER_ATTEMPT = 0.50
AGENT_TIMEOUT_SECONDS = 600


class AgentError(Exception):
    pass


def now():
    return datetime.now(timezone.utc).isoformat()


def protected_files():
    """Files the agent must not change: its inputs and its grader."""
    return sorted(
        [check.FACTS_FILE, check.LOG_FILE, os.path.join(ROOT, "scripts", "check.py"),
         os.path.join(SKILL_DIR, "SKILL.md")]
        + glob.glob(os.path.join(SKILL_DIR, "templates", "*.md"))
    )


def fingerprint(paths):
    prints = {}
    for path in paths:
        with open(path, "rb") as f:
            prints[path] = hashlib.sha256(f.read()).hexdigest()
    return prints


def file_state(path):
    if not os.path.exists(path):
        return None
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def first_prompt(doc_type, doc_rel):
    return (
        f"Read .github/skills/technical-documentation/SKILL.md and follow it exactly. "
        f"Write a new {doc_type.replace('-', ' ')} using "
        f".github/skills/technical-documentation/templates/{doc_type}.md, "
        f"data/facts.json and data/run_log.json. Save it to {doc_rel}, replacing any "
        f"existing file. Do not edit any other file."
    )


def fix_prompt(doc_type, doc_rel, problems):
    listed = "\n".join(f"- {p}" for p in problems)
    return (
        f"The check failed on {doc_rel}. Problems:\n{listed}\n\n"
        f"Fix only these problems in {doc_rel}, following "
        f".github/skills/technical-documentation/SKILL.md. Write every number with its "
        f"source, like {{9:lapsed_registration_count}}, using a fact name from "
        f"data/facts.json or data/run_log.json. Keep everything else as it is. "
        f"Do not edit any other file."
    )


def call_agent(prompt):
    """Run Claude Code headless and return its cost and duration."""
    cmd = [
        "claude", "-p", prompt,
        "--output-format", "json",
        "--allowedTools", "Read,Write,Edit",
        "--max-budget-usd", str(MAX_BUDGET_USD_PER_ATTEMPT),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True,
                          timeout=AGENT_TIMEOUT_SECONDS, cwd=ROOT)
    try:
        out = json.loads(proc.stdout)
    except json.JSONDecodeError:
        raise AgentError(f"agent returned no JSON (exit {proc.returncode}): {proc.stderr.strip()[:300]}")
    if out.get("is_error"):
        raise AgentError(f"agent reported an error: {str(out.get('result'))[:300]}")
    cost = out.get("total_cost_usd")
    return {
        "cost_usd": round(cost, 4) if cost is not None else None,
        "seconds": round((out.get("duration_ms") or 0) / 1000, 1),
    }


def save_run(record):
    os.makedirs(os.path.dirname(RUNS_FILE), exist_ok=True)
    with open(RUNS_FILE, "a") as f:
        f.write(json.dumps(record) + "\n")


def run(doc_type, max_attempts, fix_existing=False):
    doc_path = os.path.join(DOCS_DIR, f"{doc_type}.md")
    doc_rel = os.path.relpath(doc_path, ROOT)
    os.makedirs(DOCS_DIR, exist_ok=True)

    record = {"doc_type": doc_type, "started_at": now(), "attempts": [], "outcome": None}
    started = time.monotonic()
    problems = []

    try:
        with open(check.LOG_FILE) as f:
            if json.load(f).get("status") != "success":
                raise AgentError("last fetch failed; rerun fetch_gleif.py and profile_data.py first")
        guarded = fingerprint(protected_files())

        if fix_existing:
            if not os.path.exists(doc_path):
                raise AgentError(f"--fix-existing: {doc_rel} does not exist yet")
            problems, _, checked, verified = check.check(doc_path)
            record["starting_check"] = {"faithfulness": f"{verified}/{checked}", "problems": len(problems)}
            print(f"existing doc: {verified}/{checked} numbers verified, {len(problems)} problem(s)")
            if not problems:
                record["outcome"] = "passed"

        for n in range(1, max_attempts + 1):
            if record["outcome"] == "passed":
                break
            prompt = fix_prompt(doc_type, doc_rel, problems) if problems else first_prompt(doc_type, doc_rel)
            before = file_state(doc_path)
            print(f"attempt {n}: agent {'fixing' if problems else 'writing'} {doc_rel}...", flush=True)
            usage = call_agent(prompt)

            changed = [os.path.relpath(p, ROOT) for p, h in fingerprint(protected_files()).items()
                       if guarded.get(p) != h]
            if changed:
                record["attempts"].append({"n": n, **usage, "tampered": changed})
                record["outcome"] = "aborted"
                record["reason"] = f"agent changed protected files: {', '.join(changed)}"
                break

            if file_state(doc_path) in (None, before):
                problems = [f"agent did not write {doc_rel}"]
                checked = verified = 0
            else:
                problems, _, checked, verified = check.check(doc_path)

            record["attempts"].append({
                "n": n, **usage,
                "faithfulness": f"{verified}/{checked}",
                "problems": len(problems),
            })
            print(f"attempt {n}: {verified}/{checked} numbers verified, "
                  f"{len(problems)} problem(s), ${usage['cost_usd']}, {usage['seconds']}s")
            for p in problems:
                print(f"  FAIL  {p}")
            if not problems:
                record["outcome"] = "passed"

        if record["outcome"] is None:
            record["outcome"] = "needs_human"
            record["open_problems"] = problems
    except (AgentError, subprocess.TimeoutExpired) as error:
        record["outcome"] = "error"
        record["reason"] = str(error)
    finally:
        costs = [a["cost_usd"] for a in record["attempts"] if a.get("cost_usd") is not None]
        record["total_cost_usd"] = round(sum(costs), 4) if costs else None
        record["total_seconds"] = round(time.monotonic() - started, 1)
        record["finished_at"] = now()
        save_run(record)

    return record


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("doc_type", choices=DOC_TYPES)
    parser.add_argument("--max-attempts", type=int, default=3)
    parser.add_argument("--fix-existing", action="store_true",
                        help="check the doc already in docs/ and only fix what fails")
    args = parser.parse_args()

    if shutil.which("claude") is None:
        print("Claude Code CLI not found. Install it, sign in, then rerun.", file=sys.stderr)
        return 2

    record = run(args.doc_type, args.max_attempts, args.fix_existing)
    print(f"\noutcome: {record['outcome']}"
          + (f" ({record.get('reason')})" if record.get("reason") else ""))
    print(f"attempts: {len(record['attempts'])}, total cost: ${record['total_cost_usd']}, "
          f"total time: {record['total_seconds']}s")
    for p in record.get("open_problems", []):
        print(f"OPEN  {p}")
    return 0 if record["outcome"] == "passed" else 1


if __name__ == "__main__":
    sys.exit(main())