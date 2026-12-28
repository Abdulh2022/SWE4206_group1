"""Retrieve one unambiguous FAQ or return a safe miss."""

import json
import logging
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from agent.classifier import normalise

KB_PATH = Path(__file__).resolve().parents[1] / "knowledge_base" / "company_kb.json"
DEPARTMENTS = {"Billing", "Technical Support", "Complaints", "General Support"}
FILLER = set(
    "a an the to of my your i you we me do does is are how what when can could please and or for about".split()
)


@dataclass(frozen=True)
class Retrieval:
    found: bool = False
    score: float = 0.0
    entry_id: str | None = None
    context: str = ""
    department: str = "General Support"


@lru_cache(maxsize=1)
def load_entries(path: Path):
    rows = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(rows, list):
        raise ValueError("FAQ data must be an array")
    entries = []
    ids = set()
    for row in rows:
        if not isinstance(row, dict) or not all(
            isinstance(row.get(field), str) and row[field].strip()
            for field in ("id", "topic", "answer", "department")
        ):
            raise ValueError("Missing FAQ fields")
        if row["id"] in ids or row["department"] not in DEPARTMENTS:
            raise ValueError("Duplicate FAQ id or unknown department")
        ids.add(row["id"])
        keys = row.get("keywords")
        if (
            not isinstance(keys, list)
            or not keys
            or not all(
                isinstance(key, str) and set(normalise(key).split()) - FILLER
                for key in keys
            )
        ):
            raise ValueError("Invalid FAQ keywords")
        entries.append((row, tuple(normalise(key) for key in keys)))
    return tuple(entries)


def retrieve(message: str) -> Retrieval:
    try:
        entries = load_entries(KB_PATH)
    except (OSError, ValueError) as error:
        logging.getLogger(__name__).warning("FAQ unavailable: %s", error)
        return Retrieval()
    text = normalise(message)
    tokens = set(text.split()) - FILLER
    matches = []
    for row, phrases in entries:
        score = 0.0
        for phrase in phrases:
            if f" {phrase} " in f" {text} ":
                score = 1.0
                break
            terms = set(phrase.split()) - FILLER
            if len(terms) >= 2 and terms <= tokens:
                score = 0.75
        if score:
            matches.append(
                Retrieval(True, score, row["id"], row["answer"], row["department"])
            )
    # Even a strong match cannot safely resolve two distinct FAQ topics.
    return matches[0] if len(matches) == 1 else Retrieval()
