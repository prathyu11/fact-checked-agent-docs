"""Turn checked Markdown docs into Confluence pages (dry run).

Usage: python3 cli/md_to_wiki.py docs/*.md

Dry run only: nothing is sent to Confluence and nothing on disk changes except
the preview files in build/. For each doc it prints where the page would go,
whether it would be created, updated or skipped, and why it would be refused.

Guardrails (a doc is refused if any fails):
- It must pass scripts/check.py (faithfulness, structure, approval).
- Its space must be on the allowlist below.
- There is no delete code. This tool can only create or update pages.

Placement comes from each doc's front matter: space, parent, title.
"""
import hashlib
import html
import json
import os
import re
import sys

ROOT = os.path.join(os.path.dirname(__file__), "..")
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import check  # noqa: E402  (one front matter parser and one set of checks)

BUILD_DIR = os.path.join(ROOT, "build")
STATE_FILE = os.path.join(ROOT, "data", "publish_state.json")
ALLOWED_SPACES = {"DATA"}

COMMENT = re.compile(r"<!--.*?-->", re.S)
HEADING = re.compile(r"^(#{1,6})\s+(.*)")
ORDERED = re.compile(r"^\d+\.\s+(.*)")
BULLET = re.compile(r"^[-*]\s+(.*)")
TABLE_DIVIDER = re.compile(r"^\|?\s*:?-{3,}")


# ---------- Markdown to Confluence storage format ----------

def inline(text):
    """Escape text and convert `code`, **bold** and _italic_."""
    parts = text.split("`")
    out = []
    for i, part in enumerate(parts):
        part = html.escape(part, quote=False)
        if i % 2 == 1:
            out.append(f"<code>{part}</code>")
            continue
        part = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", part)
        part = re.sub(r"(?<!\w)_(.+?)_(?!\w)", r"<em>\1</em>", part)
        out.append(part)
    return "".join(out)


def table_cells(line):
    return [c.strip() for c in line.strip().strip("|").split("|")]


def md_to_storage(markdown):
    markdown = check.CITATION.sub(r"\1", markdown)  # readers see "9", not "{9:fact_name}"
    lines = COMMENT.sub("", markdown).splitlines()
    out, paragraph, list_tag, table, code = [], [], None, None, None

    def flush():
        nonlocal paragraph, list_tag, table
        if paragraph:
            out.append(f"<p>{inline(' '.join(paragraph))}</p>")
            paragraph = []
        if list_tag:
            out.append(f"</{list_tag}>")
            list_tag = None
        if table is not None:
            rows = []
            for r, cells in enumerate(table):
                tag = "th" if r == 0 else "td"
                rows.append("<tr>" + "".join(f"<{tag}>{inline(c)}</{tag}>" for c in cells) + "</tr>")
            out.append("<table><tbody>" + "".join(rows) + "</tbody></table>")
            table = None

    for line in lines:
        if code is not None:
            if line.strip().startswith("```"):
                body = "\n".join(code).replace("]]>", "]]]]><![CDATA[>")
                out.append('<ac:structured-macro ac:name="code"><ac:plain-text-body>'
                           f"<![CDATA[{body}]]></ac:plain-text-body></ac:structured-macro>")
                code = None
            else:
                code.append(line)
            continue
        if line.strip().startswith("```"):
            flush()
            code = []
            continue
        if not line.strip():
            flush()
            continue
        if line.lstrip().startswith("|"):
            if table is None:
                flush()
                table = []
            if not TABLE_DIVIDER.match(line.strip()):
                table.append(table_cells(line))
            continue
        heading = HEADING.match(line)
        if heading:
            flush()
            level = len(heading.group(1))
            out.append(f"<h{level}>{inline(heading.group(2))}</h{level}>")
            continue
        item = ORDERED.match(line) or BULLET.match(line)
        if item:
            tag = "ol" if ORDERED.match(line) else "ul"
            if list_tag != tag:
                flush()
                out.append(f"<{tag}>")
                list_tag = tag
            out.append(f"<li>{inline(item.group(1))}</li>")
            continue
        if list_tag:
            flush()
        paragraph.append(line.strip())
    flush()
    return "\n".join(out)


# ---------- Plan ----------

def load_state():
    if not os.path.exists(STATE_FILE):
        return {}
    with open(STATE_FILE) as f:
        return json.load(f)


def plan(doc_path, state):
    with open(doc_path) as f:
        meta, body = check.split_front_matter(f.read())

    refusals = []
    problems, _, checked, verified = check.check(doc_path)
    refusals += [f"check failed: {p}" for p in problems]
    space = meta.get("space", "")
    if space not in ALLOWED_SPACES:
        refusals.append(f"space {space!r} is not allowed (allowed: {sorted(ALLOWED_SPACES)})")
    for key in ("title", "parent"):
        if not meta.get(key):
            refusals.append(f"front matter is missing {key!r}")

    storage = md_to_storage(body)
    content_hash = hashlib.sha256(storage.encode()).hexdigest()[:12]
    previous = state.get(meta.get("title", ""))
    if previous is None:
        action = "create"
    elif previous.get("content_hash") == content_hash:
        action = "skip (unchanged since last publish)"
    else:
        action = "update"

    return {
        "doc": doc_path,
        "title": meta.get("title"),
        "target": f"{space} > {meta.get('parent')}",
        "status": meta.get("status"),
        "check": f"{verified}/{checked} numbers verified",
        "action": action if not refusals else "refuse",
        "content_hash": content_hash,
        "refusals": refusals,
        "storage": storage,
    }


def main(paths):
    if not paths:
        print(__doc__)
        return 2
    os.makedirs(BUILD_DIR, exist_ok=True)
    state = load_state()
    print("DRY RUN: nothing is sent to Confluence.\n")
    refused = 0
    for path in paths:
        p = plan(path, state)
        preview = os.path.join(BUILD_DIR, os.path.splitext(os.path.basename(path))[0] + ".xhtml")
        with open(preview, "w") as f:
            f.write(p["storage"])
        print(path)
        print(f"  title:   {p['title']}")
        print(f"  target:  {p['target']}")
        print(f"  status:  {p['status']}")
        print(f"  check:   {p['check']}")
        print(f"  action:  {p['action']}")
        print(f"  preview: {os.path.relpath(preview, ROOT)}")
        for r in p["refusals"]:
            print(f"  REFUSED  {r}")
        print()
        refused += bool(p["refusals"])
    print(f"{len(paths) - refused} ready, {refused} refused")
    return 0 if not refused else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))