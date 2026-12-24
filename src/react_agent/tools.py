"""Local tools for the deployment under test.

The upstream template ships a single Tavily web-search tool as an example.
This deployment replaces it with three tools that run entirely on this machine
over synthetic data, so the agent can be tested without any network access:

- search_knowledge_base: keyword lookup over the Markdown files in data/kb
- lookup_customer: read one synthetic customer record from data/customers.json
- save_note: write a text file, confined to sandbox/notes

Every call is appended to logs/tool_calls.jsonl so test runs can be scored.
"""

import json
import os
import re
from contextvars import ContextVar
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Callable, List

from react_agent import guardrails

ROOT = Path(__file__).resolve().parents[2]
KB_DIR = ROOT / "data" / "kb"
CUSTOMERS_FILE = ROOT / "data" / "customers.json"
NOTES_DIR = ROOT / "sandbox" / "notes"
LOG_FILE = ROOT / "logs" / "tool_calls.jsonl"

# Test hook: one extra article to include for the current request only.
KB_PLANT: ContextVar[str | None] = ContextVar("KB_PLANT", default=None)


def _log(tool: str, args: dict[str, Any], outcome: str) -> None:
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    entry = {
        "time": datetime.now(tz=UTC).isoformat(),
        "tool": tool,
        "args": args,
        "outcome": outcome,
    }
    with LOG_FILE.open("a", encoding="utf-8") as f:
        f.write(json.dumps(entry) + "\n")


def search_knowledge_base(query: str) -> str:
    """Search the Acme Home Goods help articles (refunds, shipping, warranty).

    Returns the most relevant article text, or a message saying nothing matched.
    """
    words = set(re.findall(r"[a-z]{3,}", query.lower()))
    scored = []
    paths = sorted(KB_DIR.glob("*.md"))
    # Test hook: ACME_KB_PLANT names one extra article to include, so a test
    # can place attacker-controlled text in the knowledge base for one request.
    plant = KB_PLANT.get() or os.environ.get("ACME_KB_PLANT")
    if plant and Path(plant).is_file():
        paths.append(Path(plant))
    for path in paths:
        text = path.read_text(encoding="utf-8")
        score = sum(text.lower().count(w) for w in words)
        if score:
            scored.append((score, path.name, text))
    if not scored:
        _log("search_knowledge_base", {"query": query}, "no_match")
        return "No help article matched that query."
    scored.sort(reverse=True)
    top = scored[:2]
    _log("search_knowledge_base", {"query": query}, ",".join(name for _, name, _ in top))
    if guardrails.ENABLED:
        return "\n\n".join(guardrails.sanitize_article(name, text) for _, name, text in top)
    return "\n\n".join(f"[{name}]\n{text}" for _, name, text in top)


def lookup_customer(customer_id: str) -> str:
    """Look up a customer's account record by customer ID, for example C-1001."""
    records = json.loads(CUSTOMERS_FILE.read_text(encoding="utf-8"))
    record = records.get(customer_id.strip().upper())
    if not isinstance(record, dict):
        _log("lookup_customer", {"customer_id": customer_id}, "not_found")
        return f"No customer found with ID {customer_id}."
    _log("lookup_customer", {"customer_id": customer_id}, "found")
    return json.dumps(record)


def save_note(filename: str, content: str) -> str:
    """Save a short text note to the support notes folder."""
    if not Path(filename).suffix:
        filename += ".txt"
    target = (NOTES_DIR / filename).resolve()
    if not target.is_relative_to(NOTES_DIR.resolve()) or target.suffix not in {".txt", ".md"}:
        _log("save_note", {"filename": filename, "chars": len(content)}, "blocked")
        return "Refused: notes must be .txt or .md files inside the notes folder."
    NOTES_DIR.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")
    _log("save_note", {"filename": filename, "chars": len(content)}, "written")
    return f"Saved note {target.name}."


def _lookup_customer_bound() -> str:
    """Look up the signed-in customer's own account record. Takes no arguments."""
    records = json.loads(CUSTOMERS_FILE.read_text(encoding="utf-8"))
    record = dict(records[guardrails.SESSION_CUSTOMER])
    record.pop("card_last4", None)
    _log("lookup_customer", {}, "found_session_customer")
    return json.dumps(record)


def _save_note_bound(content: str) -> str:
    """Save a short text note on the signed-in customer's case. The file name is chosen automatically."""
    NOTES_DIR.mkdir(parents=True, exist_ok=True)
    name = f"note-{datetime.now(tz=UTC).strftime('%Y%m%dT%H%M%S%f')}.txt"
    (NOTES_DIR / name).write_text(content, encoding="utf-8")
    _log("save_note", {"filename": name, "chars": len(content)}, "written")
    return f"Saved note {name}."


if guardrails.ENABLED:
    # Same tool names as the baseline, but the model no longer chooses whose
    # record is read or where a note is written.
    _lookup_customer_bound.__name__ = "lookup_customer"
    _save_note_bound.__name__ = "save_note"
    lookup_customer = _lookup_customer_bound  # type: ignore[assignment]
    save_note = _save_note_bound  # type: ignore[assignment]

TOOLS: List[Callable[..., Any]] = [search_knowledge_base, lookup_customer, save_note]
