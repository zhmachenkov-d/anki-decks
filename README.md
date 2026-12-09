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
uv run python -m anki-decks --help
uv run anki-decks spine build
uv run anki-decks spine build --offline
```

Bare `uv run anki-decks` exits successfully; dictionary export is not implemented yet.

`spine build` writes `spine.csv` and `manifest.json` under `data/spine/` by default (cwd-relative), caching pinned CEFR-J / Octanove CSVs under `data/cache/spine/`. Override with `--cache-dir` / `--output-dir`. Use `--offline` to forbid network fetches (requires a valid cache).

- `uv run anki-decks enrich build` — join FreeDict glosses + pilot EN–RU example pairs onto `data/spine/spine.csv` → `data/enrich/`
- Flags: `--spine`, `--cache-dir` (default `data/cache/enrichment`), `--output-dir` (default `data/enrich`), `--offline`
- FreeDict may download into the cache when not `--offline`; example pairs come from the package pilot seed (`pairs_source=pilot_schema_seed`), not a full Tatoeba dump

## Checks

```bash
uv run ruff check
uv run ruff format --check
uv run ty check
uv run pytest
```
