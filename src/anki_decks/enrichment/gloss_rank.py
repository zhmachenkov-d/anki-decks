"""Shared RU gloss demotion ranking for FreeDict fallback and kaikki extract."""

from __future__ import annotations

import re
from collections.abc import Sequence

from anki_decks.enrichment.model import SchemaError

_DEMOTE_EXACT: frozenset[str] = frozenset(
    {
        "везде",
        "лайк",
        "лайкать",
        "лайкнуть",
        "жопа",
        "задница",
        "попа",
        "ягодицы",
    }
)
_DEMOTE_PREFIXES: tuple[str, ...] = ("лайк", "жоп", "задниц")


def _strip_stress(text: str) -> str:
    # FreeDict stress only (U+0301). Do not strip all Mn — that would turn й→и, ё→е.
    return text.replace("\u0301", "")


def _normalize_quote(text: str) -> str:
    return _strip_stress(text).casefold()


def _has_cyrillic(text: str) -> bool:
    return any("\u0400" <= c <= "\u04ff" for c in text)


def _looks_proper_name(text: str) -> bool:
    s = _strip_stress(text)
    return re.fullmatch(r"[А-ЯЁ][а-яё]+(?:-[А-ЯЁа-яё]+)*", s) is not None


def _demotion_score(quote: str) -> int:
    score = 0
    if not _has_cyrillic(quote):
        score += 1000
    norm = _normalize_quote(quote)
    if norm in _DEMOTE_EXACT:
        score += 100
    if any(norm.startswith(p) for p in _DEMOTE_PREFIXES):
        score += 50
    if _looks_proper_name(quote):
        score += 20
    score += len(quote) // 40
    return score


def rank_quotes(quotes: Sequence[str]) -> str:
    if not quotes:
        raise SchemaError("empty gloss quotes")
    best_score = 0
    best_index = 0
    best_quote = quotes[0]
    for i, quote in enumerate(quotes):
        score = _demotion_score(quote)
        if i == 0 or (score, i) < (best_score, best_index):
            best_score = score
            best_index = i
            best_quote = quote
    return best_quote


def rank_kaikki_candidates(candidates: Sequence[tuple[str, int]]) -> str:
    """candidates = (gloss, sense_count) in first-seen order; sense_count >= 1."""
    if not candidates:
        raise SchemaError("empty gloss quotes")
    best_score = 0
    best_count = 0
    best_index = 0
    best_gloss = candidates[0][0]
    for i, (gloss, sense_count) in enumerate(candidates):
        score = _demotion_score(gloss)
        # Minimize demotion; among ties maximize sense_count; then earlier index.
        key = (score, -sense_count, i)
        best_key = (best_score, -best_count, best_index)
        if i == 0 or key < best_key:
            best_score = score
            best_count = sense_count
            best_index = i
            best_gloss = gloss
    return best_gloss
