# anki-decks

Export English→Anki decks with Russian learner-facing glosses. Spine: CEFR-J (A1–B2) + Octanove (C1–C2) with optional LexiCore-5000 overlay (not a membership filter); packaging is one hierarchical deck (root → CEFR subdecks). This repo is at the Python scaffold stage (CLI entrypoint only; export pipeline comes later).

## Setup

Requires Python 3.14+ and [uv](https://docs.astral.sh/uv/).

```bash
uv sync
```

## CLI

```bash
uv run anki-decks --help
uv run python -m anki_decks --help
```

Bare `uv run anki-decks` exits successfully; dictionary export is not implemented yet.

## Checks

```bash
uv run ruff check
uv run ruff format --check
uv run ty check
uv run pytest
```
