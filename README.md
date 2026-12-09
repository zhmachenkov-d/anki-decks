# anki-decks

Export English dictionaries into Anki decks with Russian learner-facing glosses. This repo is at the Python scaffold stage (CLI entrypoint only; export pipeline comes later).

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
