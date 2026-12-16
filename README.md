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
./scripts/rebuild-apkg.sh
./scripts/rebuild-apkg.sh --clean-cache
```

`build` runs spine → enrich → notes → pack. Prefer `--offline` for deterministic rebuilds (no network). Without `--offline`, spine/enrich may download on cache miss like the stage commands. Offline requires warm spine pin files under `data/cache/spine` and FreeDict plus Tatoeba `sentences_detailed.tar.bz2` and `links.tar.bz2` under `data/cache/enrichment/` (no package bundle fallback). Custom path layouts use the stage commands below.

`./scripts/rebuild-apkg.sh` always removes `data/{spine,enrich,notes,pack,qa}`, then runs offline `build` + `qa report`. With `--clean-cache` it also clears `data/cache/{spine,enrichment}` and runs `build` without `--offline` so pins can re-download.

`spine build` writes `spine.csv` and `manifest.json` under `data/spine/` by default (cwd-relative), caching pinned CEFR-J / Octanove / LexiCore CSVs under `data/cache/spine/`. Override with `--cache-dir` / `--output-dir`. Use `--offline` to forbid network fetches (requires a valid cache). The LexiCore-5000 pin (`LexiCore_5000.csv`, CC BY 4.0) is required for a successful build (same hybrid fetch as the OLP pins).

- `uv run anki-decks enrich build` — join primary kaikki RU glosses (FreeDict fallback) + EN–RU examples derived from pinned Tatoeba dumps + package-bundled morph forms onto `data/spine/spine.csv` → `data/enrich/` (includes `forms.csv`)
- Flags: `--spine`, `--cache-dir` (default `data/cache/enrichment`), `--output-dir` (default `data/enrich`), `--offline`
- Primary learner RU glosses come from package-bundled `kaikki-en-ru-gloss.csv` (empty pin URL; copies into cache on miss even under `--offline`); FreeDict is fallback when kaikki misses; regenerate the extract offline via `python -m anki_decks.enrichment.gloss_extract`; packaged `gloss_overrides.csv` may force pedagogical goldens
- FreeDict may download into the cache when not `--offline`; example pairs are derived from dumps downloaded/cached from `downloads.tatoeba.org` (`pairs_source=tatoeba_exports`); offline needs both dump archives in the enrichment cache; morph `morph-en-forms.csv` is package-bundled (empty pin URL) and copies into cache on miss even under `--offline`
- Breaking: re-run `enrich build` once so existing enrich dirs gain `forms.csv` before `notes build`

- `uv run anki-decks notes build` — collapse spine + enrichment layers into lemma-only notes → `data/notes/`
- Flags: `--spine`, `--enrich-dir` (default `data/enrich`), `--output-dir` (default `data/notes`)
- One note per lemma; CEFR is min band among glossed POS rows; no network; `forms` from enrichment morph layer when present; note type `anki_decks_en_ru_v3` (`notes.v2`, seven fields, no `gender`) with Recognition (lemma → gloss) and Production (pos+gloss → type lemma) sibling cards in the same CEFR subdeck; rebuild notes→pack after upgrade; if a collection already has `anki_decks_en_ru_v2`, delete those notes/notetype (or use a fresh profile) before importing v3

- `uv run anki-decks pack build` — pack notes artifacts into hierarchical `.apkg` → `data/pack/`
- Flags: `--notes-dir` (default `data/notes`), `--output-dir` (default `data/pack`), `--notice` (default `NOTICE`)
- Output: `deck.apkg` + `NOTICE` sidecar + `manifest.json`; root deck `English CEFR` with subdecks A1…C2; no network
- Optional manual check: import `data/pack/deck.apkg` into Anki (empty CEFR bands may be omitted by Anki on import); redistribute the whole output directory, not the `.apkg` alone

- `uv run anki-decks qa report` — coverage stats over `data/spine/spine.csv` + `data/notes/` → `data/qa/coverage.json`
- Flags: `--spine` (default `data/spine/spine.csv`), `--notes-dir` (default `data/notes`), `--output-dir` (default `data/qa`)
- Read-only and offline; not invoked by `anki-decks build`

## Known limitations

- Examples are Tatoeba CC BY 2.0 FR with per-sentence author usernames on example rows.
- Primary RU glosses come from a filtered Wiktionary/kaikki extract bundled as `kaikki-en-ru-gloss.csv` (CC BY-SA 4.0); FreeDict eng-rus is the fallback; regenerate via `python -m anki_decks.enrichment.gloss_extract`; overrides may force goldens.
- Inflectional `forms` come from a filtered Wiktionary/kaikki extract bundled as `morph-en-forms.csv` (CC BY-SA); regenerate offline via `python -m anki_decks.enrichment.morph_extract`.
- `forms` may still be empty when morph misses a lemma (`notes_empty_forms` in QA).
- Production prompts often concatenate multi-POS or slash-lemma gloss noise; typed answers must match the stored lowercased `lemma` field.
- Anki sibling bury can delay the Production card after reviewing Recognition (or the reverse); both cards share the same note and CEFR subdeck.
- After a full offline build, run `uv run anki-decks qa report` to publish gap counts (`lemmas_missing_notes`, `notes_missing_examples`, empty forms, `notes_by_cefr`).
- `spine.csv` is `spine.v2` with `lexicore_rank` and `lexicore_total_count` (empty when the lemma is absent from LexiCore, including many C2 rows). Overlay columns are operator/analytics fields — not note/card fields.
- Manifest `lexicore_*_row_count` is per spine row; `qa report` `spine_lexicore_*_lemmas` is per distinct lemma. Rebuild spine after upgrading before relying on QA LexiCore counters.

## Checks

```bash
uv run ruff check
uv run ruff format --check
uv run ty check
uv run pytest
```
