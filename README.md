# anki-decks

Export English→Anki decks with Russian learner-facing glosses. Spine: CEFR-J (A1–B2) + Octanove (C1–C2) with optional LexiCore-5000 overlay (not a membership filter); packaging is one hierarchical deck (root → CEFR subdecks). Operators rebuild with `anki-decks build` (spine → enrich → notes → pack) or the individual stage commands.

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

One-shot pipeline (cwd-relative `data/…` defaults):

```bash
uv run anki-decks build --offline
uv run anki-decks build --notice NOTICE
```

`build` runs spine → enrich → notes → pack. Prefer `--offline` for deterministic rebuilds (no network). Without `--offline`, spine/enrich may download on cache miss like the stage commands. Offline requires warm spine pin files under `data/cache/spine` and FreeDict plus Tatoeba `sentences_detailed.tar.bz2` and `links.tar.bz2` under `data/cache/enrichment/` (no package bundle fallback). Custom path layouts use the stage commands below.

`spine build` writes `spine.csv` and `manifest.json` under `data/spine/` by default (cwd-relative), caching pinned CEFR-J / Octanove CSVs under `data/cache/spine/`. Override with `--cache-dir` / `--output-dir`. Use `--offline` to forbid network fetches (requires a valid cache).

- `uv run anki-decks enrich build` — join FreeDict glosses + EN–RU examples derived from pinned Tatoeba dumps + package-bundled morph forms onto `data/spine/spine.csv` → `data/enrich/` (includes `forms.csv`)
- Flags: `--spine`, `--cache-dir` (default `data/cache/enrichment`), `--output-dir` (default `data/enrich`), `--offline`
- FreeDict may download into the cache when not `--offline`; example pairs are derived from dumps downloaded/cached from `downloads.tatoeba.org` (`pairs_source=tatoeba_exports`); offline needs both dump archives in the enrichment cache; morph `morph-en-forms.csv` is package-bundled (empty pin URL) and copies into cache on miss even under `--offline`
- Breaking: re-run `enrich build` once so existing enrich dirs gain `forms.csv` before `notes build`

- `uv run anki-decks notes build` — collapse spine + enrichment layers into lemma-only notes → `data/notes/`
- Flags: `--spine`, `--enrich-dir` (default `data/enrich`), `--output-dir` (default `data/notes`)
- One note per lemma; CEFR is min band among glossed POS rows; no network; `forms` from enrichment morph layer when present; `gender` still empty

- `uv run anki-decks pack build` — pack notes artifacts into hierarchical `.apkg` → `data/pack/`
- Flags: `--notes-dir` (default `data/notes`), `--output-dir` (default `data/pack`), `--notice` (default `NOTICE`)
- Output: `deck.apkg` + `NOTICE` sidecar + `manifest.json`; root deck `English CEFR` with subdecks A1…C2; no network
- Optional manual check: import `data/pack/deck.apkg` into Anki (empty CEFR bands may be omitted by Anki on import); redistribute the whole output directory, not the `.apkg` alone

- `uv run anki-decks qa report` — coverage stats over `data/spine/spine.csv` + `data/notes/` → `data/qa/coverage.json`
- Flags: `--spine` (default `data/spine/spine.csv`), `--notes-dir` (default `data/notes`), `--output-dir` (default `data/qa`)
- Read-only and offline; not invoked by `anki-decks build`

## Known limitations

- Examples are Tatoeba CC BY 2.0 FR with per-sentence author usernames on example rows.
- Inflectional `forms` come from a filtered Wiktionary/kaikki extract bundled as `morph-en-forms.csv` (CC BY-SA); regenerate offline via `python -m anki_decks.enrichment.morph_extract`.
- Note field `gender` remains empty for English cards; `forms` may still be empty when morph misses a lemma (`notes_empty_forms` in QA).
- After a full offline build, run `uv run anki-decks qa report` to publish gap counts (`lemmas_missing_notes`, `notes_missing_examples`, empty forms/gender, `notes_by_cefr`).

## Checks

```bash
uv run ruff check
uv run ruff format --check
uv run ty check
uv run pytest
```
