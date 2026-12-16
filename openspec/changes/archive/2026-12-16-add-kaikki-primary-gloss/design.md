# Technical Design: Add kaikki as primary RU gloss source

- **Status:** In Review
- **Target Release:** next enrichment PR after FreeDict selector work is synced/archived (or fold that baseline into this PR’s living-spec sync)

---

## Part 1: Feature Architecture (FeatureRange)

### 1. Heilmeier Catechism & Problem Context

1. **What are we trying to do?** Make learner RU glosses come primarily from Wiktionary/kaikki translations, with FreeDict only as fallback and a thin override table on top.
2. **How is it done today, and what are the limits of current practice?** Code already ranks FreeDict quotes and applies `gloss_overrides.csv` (`enrichment.v3` in code). Living main specs may still describe FreeDict-first/`enrichment.v2`. FreeDict inventory/order still yields bad high-frequency senses (`act`→акт, `do`→ведь).
3. **What is new in our approach and why do we think it will succeed?** Reuse the morph offline-extract → empty-URL package pin pattern for a `kaikki-en-ru-gloss.csv`; join with precedence override → kaikki exact → FreeDict; share one demotion junk filter; at extract time break demotion ties by cross-sense frequency; seed thin overrides for known pedagogical goldens.
4. **Who cares? If we are successful, what difference will it make?** Card `gloss_ru` (and Production prompts) become pedagogically closer to core senses without hand-editing thousands of overrides.
5. **What are the risks?** Kaikki RU coverage holes increase FreeDict fallback rate; demotion alone does not pick among equally clean Cyrillic senses—frequency + overrides close that gap; unarchived FreeDict-selector delta vs living specs can confuse sync—this design’s DetailedRange assumes end-state contracts in the change delta.
6. **How much will it cost?** No new Python deps; one more bundled CSV (~morph scale); offline extract CPU over local kaikki JSONL; enrich join stays in-process.
7. **How long will it take?** One enrichment-focused PR (extract module, pin, join, tests, NOTICE/README).
8. **What are the mid-term and final "exams" to check for success?** `uv run ruff check` / `ruff format --check`, `uv run ty check`, `uv run pytest`; manifest `enrichment.v4` with `gloss_match_kaikki`; golden overrides force `act,noun→действие`, `do,verb→делать`, `achieve,verb→достигать`; extract fixture proves cross-sense frequency beats first-listed theatrical/legal sense when demotion ties; FreeDict still fills kaikki misses; fallback rate = `(gloss_match_pos + gloss_match_lemma_fallback + gloss_match_slash_variant) / gloss_row_count` is observable from manifest counters.

### 2. System Architecture & Component Interaction

```text
  local kaikki JSONL          package gloss_overrides.csv
         |                              |
         v                              |
  gloss_extract (offline)               |
  demote + sense-frequency rank         |
         |                              |
         v                              v
  kaikki-en-ru-gloss.csv ----pin----> enrich build
  (empty URL, sha256)                     |
         FreeDict pin --------------------+
                                          |
                                          v
                    select: override > kaikki exact > freedict
                                          |
                                          v
                                    gloss.csv + manifest v4
```

- **Component Responsibilities:** Offline `gloss_extract` owns kaikki → ranked single gloss per `(lemma, spine_pos)`. Enrich join owns precedence and match_kind accounting. FreeDict path keeps today’s ranked selector as fallback only (including slash lemmas).
- **Protocol & API Contracts:** Pin id `kaikki_gloss`, filename `kaikki-en-ru-gloss.csv`, header `lemma,pos,gloss_ru`. Match kinds: `override`, `kaikki`, `pos`, `lemma_fallback`, `slash_variant`. Schema `enrichment.v4` adds `gloss_match_kaikki` to the gloss-kind sum. No new third-party dependencies.

### 3. Decisions & Trade-offs Weighed

- **Decision 1: Kaikki primary + FreeDict fallback**
  - **Rationale:** Operator explore choice A.
  - **Trade-off:** Dual sources; fallback rate monitored via existing kind counters.
  - **Alternatives Considered:** Kaikki-only; kaikki+overrides without FreeDict.

- **Decision 2: Shared demotion junk filter + extract-only frequency tie-break; thin golden overrides for named lemmas only**
  - **Rationale:** Operator chose a light ranker, not LLM/multi-gloss. FreeDict demotion alone cannot prefer `действие` over `акт` (both score 0). Cross-sense frequency among tied candidates improves extract quality at scale. Packaged overrides for `act`/`do`/`achieve` are an explicit residual insurance layer for those named lemmas—not a second ranker—and join scenarios for `match_kind=kaikki` MUST use other lemmas so override and kaikki-primary contracts do not collide.
  - **Trade-off:** Ranker is not a full sense classifier; a few override rows remain.
  - **Alternatives Considered:** First translation only; divergent kaikki-only heuristics without overrides; multi-gloss join.

- **Decision 3: Rank at extract time into one CSV cell**
  - **Rationale:** Matches morph’s simple join; enrich stays a lookup.
  - **Trade-off:** Ranker rule changes require re-extract + pin sha bump.
  - **Alternatives Considered:** Store all candidates and rank at join.

- **Decision 4: Kaikki join is exact `(lemma,pos)` only; no kaikki slash walker; no kaikki lemma_fallback**
  - **Rationale:** YAGNI—FreeDict step already retains slash lemmas via `slash_variant`. Wrong-POS gloss is worse than FreeDict fallback.
  - **Trade-off:** Slash spine lemmas never take a kaikki gloss unless an exact full-lemma extract row exists (rare).
  - **Alternatives Considered:** Join-time kaikki slash; morph-style POS-mismatched lemma fallback; extract-time slash-key expansion.

- **Decision 5: Package-bundled pin; raw kaikki forbidden at enrich runtime**
  - **Rationale:** Existing enrichment pin policy; morph precedent.
  - **Trade-off:** Operators need local kaikki to regenerate the bundle; dump identity is recorded in the PR that bumps the pin sha (not a second pin).
  - **Alternatives Considered:** Runtime JSONL join.

- **Decision 6: Shared scorer module `gloss_rank.py`**
  - **Rationale:** Offline extract must not create an ingest↔extract import cycle; morph stays self-contained for forms.
  - **Trade-off:** One small new module.
  - **Alternatives Considered:** Extract imports `ingest`; duplicate weights.

---

## Detailed Implementation Plan

### 4. Target Scope & File Boundary Allowlist

- **New Files to Create:**
  - `src/anki_decks/enrichment/gloss_rank.py` — demotion helpers + `rank_quotes` + `rank_kaikki_candidates` (moved out of `ingest.py`)
  - `src/anki_decks/enrichment/gloss_extract.py` — offline regenerator; CLI `python -m anki_decks.enrichment.gloss_extract`
  - `src/anki_decks/enrichment/kaikki-en-ru-gloss.csv` — **full** spine extract committed for merge (not a fixture-sized stand-in)
  - `tests/test_gloss_extract.py` — extract/rank unit tests
  - `tests/fixtures/enrichment/kaikki_gloss_sample.jsonl` — miniature English wiktextract objects with `senses[].translations[]`
  - `tests/fixtures/enrichment/expected_kaikki_gloss_extract.csv` — expected extract output for the sample JSONL + tiny spine fixture
- **Existing Files to Modify:**
  - `src/anki_decks/enrichment/pins.json` — add `kaikki_gloss` pin (empty URL; sha256 of bundled CSV)
  - `src/anki_decks/enrichment/model.py` — `SCHEMA_VERSION = "enrichment.v4"`; `EnrichBuildResult.gloss_match_kaikki: int`; `GlossRow.match_kind` comment includes `kaikki`; update `NOTICE_TEXT` bytes to match repo-root `NOTICE`
  - `src/anki_decks/enrichment/ingest.py` — import scorer from `gloss_rank`; resolve `kaikki_gloss`; `load_kaikki_gloss_index`; rewrite `select_gloss` / `join_enrichment` / `write_artifacts` / `build_enrichment` for five pins + `gloss_match_kaikki`
  - `src/anki_decks/enrichment/gloss_overrides.csv` — seed golden rows: `act,noun,действие`; `do,verb,делать`; `achieve,verb,достигать` (keep any existing rows; first-wins on load)
  - `pyproject.toml` — hatch force-include for `kaikki-en-ru-gloss.csv` (no new third-party deps)
  - `tests/test_enrichment_build.py` — `_fixture_pins` grows to five pins (add `kaikki_gloss` with fixture CSV bytes + sha); `test_load_pins_production_set` asserts five ids including `kaikki_gloss`; expected gloss/manifest v4
  - `tests/test_enrichment_join.py` — pass `kaikki_index`; assert override > kaikki > FreeDict; kaikki miss → FreeDict; manifest-kind counters
  - `tests/test_enrichment_cache.py` — offline kaikki_gloss miss → bundle copy (mirror morph test)
  - `tests/fixtures/enrichment/*` — fixture `kaikki-en-ru-gloss.csv` (tiny) for join/build; update `expected_gloss.csv` / manifest expectations as needed
  - `README.md` — gloss provenance bullets (see Step 4)
  - `NOTICE` — primary kaikki gloss + FreeDict fallback wording (see Step 4)
- **Explicitly Prohibited Files:**
  - `src/anki_decks/spine/**`, `src/anki_decks/notes/**`, `src/anki_decks/pack/**`, `src/anki_decks/qa/**`
  - Raw kaikki dumps committed to the repo
  - New third-party deps in `pyproject.toml` (force-include only)
  - Tatoeba/forms algorithm rewrites beyond wiring the new pin into `ensure_cached`
  - Kaikki join-time slash walker or kaikki lemma_fallback

### 5. Step-by-Step Execution Logic

#### Step 0: Extract shared demotion scorer to `gloss_rank.py`

Move from `ingest.py` into `gloss_rank.py` (public names, no leading underscore required for the exported API):

- `_DEMOTE_EXACT`, `_DEMOTE_PREFIXES` (same frozensets as today)
- `_strip_stress`, `_normalize_quote`, `_has_cyrillic`, `_looks_proper_name`
- `rank_quotes(quotes: Sequence[str]) -> str` — identical FreeDict behavior; empty → `SchemaError("empty gloss quotes")`

Add extract-only:

```python
def rank_kaikki_candidates(
    candidates: Sequence[tuple[str, int]],
) -> str:
    """candidates = (gloss, sense_count) in first-seen order; sense_count >= 1."""
```

Algorithm for `rank_kaikki_candidates`:

1. If `candidates` is empty → raise `SchemaError("empty gloss quotes")`.
2. Let `texts = [g for g, _ in candidates]`.
3. Compute demotion score for each text with the same terms as `rank_quotes`.
4. Among minimal demotion score, pick the candidate with **maximal** `sense_count`.
5. Among remaining ties, pick earlier first-seen order (stable index).

`ingest.py` MUST `from anki_decks.enrichment.gloss_rank import rank_quotes` (and any helpers still needed locally). Do not leave a duplicate scorer in `ingest.py`. Do not create a shared POS-constants module—`gloss_extract` imports `KAIKKI_POS_TO_SPINE` and `load_spine_pos_by_lemma` from `morph_extract` only.

Verify: existing FreeDict ranker tests (`like`/`abroad`) still pass.

#### Step 1: Offline gloss extract

Add `gloss_extract.py` mirroring `morph_extract.py` structure:

- `MAX_JSONL_LINE_BYTES = 8 * 1024 * 1024` (same as morph).
- CLI: `argparse` with `--kaikki`, `--spine`, `--output` all `required=True` (no defaults). `main` → `SystemExit` on missing files; print `wrote N gloss rows to …` on stderr; return 0.
- `extract_gloss(kaikki_path: Path, spine_path: Path, output_path: Path) -> int`:
  1. `spine_pos_by_lemma = load_spine_pos_by_lemma(spine_path)` from `morph_extract`.
  2. Accumulators: `candidates: dict[tuple[str, str], dict[str, int]]` mapping identity → `{gloss: sense_count}` preserving insertion order of first-seen glosses (use `dict`).
  3. Stream JSONL like morph (`lang_code == "en"`; lemma lower; POS via `KAIKKI_POS_TO_SPINE`; skip unmapped / non-spine POS).
  4. For each matching object, collect translation lists from (a) top-level `translations` when it is a `list` (raw wiktextract/kaikki shape) and (b) each `senses[]` dict’s `translations` when that field is a `list` (fixtures / alternate dumps). For each translation element in those lists:
     - Skip if not a `dict`.
     - Accept only `el.get("lang_code") == "ru"` (no `lang`/`code` fallbacks).
     - `gloss = str(el.get("word") or "").strip()`; skip if empty.
     - Increment `candidates[key][gloss]` by 1 (first insert establishes order).
  5. After the full stream: for each key, build `[(g, n), …]` in dict insertion order; `gloss_ru = rank_kaikki_candidates(...)`; omit keys with empty candidate maps (do not call ranker).
  6. Write CSV header `lemma,pos,gloss_ru` with `csv.writer(..., lineterminator="\n")`, rows sorted by `(lemma, pos)` like morph.
- Do **not** morph-style first-wins on the first JSONL object: accumulate across all matching objects, then rank once.

Verify: `tests/test_gloss_extract.py` runs extract on `tests/fixtures/enrichment/kaikki_gloss_sample.jsonl` + a tiny spine CSV fixture and equals `expected_kaikki_gloss_extract.csv`. Fixture MUST include a case where demotion ties and higher `sense_count` wins over an earlier theatrical/legal gloss.

#### Step 2: Pin + cache resolve + wheel force-include

Add pin object to `pins.json`:

```json
{
  "id": "kaikki_gloss",
  "filename": "kaikki-en-ru-gloss.csv",
  "url": "",
  "sha256": "<sha256 of bundled src/anki_decks/enrichment/kaikki-en-ru-gloss.csv>",
  "license": "CC BY-SA 4.0",
  "attribution": "Filtered EN→RU gloss extract from Wiktionary via kaikki.org / wiktextract; attribute Wiktionary/kaikki"
}
```

In `pyproject.toml` under `[tool.hatch.build.targets.wheel.force-include]` add exactly:

```toml
"src/anki_decks/enrichment/kaikki-en-ru-gloss.csv" = "anki_decks/enrichment/kaikki-en-ru-gloss.csv"
```

`build_enrichment` required pin id set becomes exactly:

```python
{"freedict", "tatoeba_sentences_detailed", "tatoeba_links", "morph_forms", "kaikki_gloss"}
```

with `len(pin_list) != 5` → `SchemaError` message:

```text
pins must include freedict, tatoeba_sentences_detailed, tatoeba_links, morph_forms, and kaikki_gloss
```

Resolve `kaikki_gloss` via the same empty-URL `ensure_cached` bundle-copy path as `morph_forms`. No new pin id constants in `model.py`.

Verify: offline miss+bundle copy test for `kaikki_gloss`; missing bundle fails; `test_load_pins_production_set` sees five pins.

#### Step 3: Join precedence + signatures

Add:

```python
def load_kaikki_gloss_index(path: Path) -> dict[tuple[str, str], str]:
```

Behavior (parallel to `load_gloss_overrides`):

- Require header columns `lemma`, `pos`, `gloss_ru` else `SchemaError(f"kaikki gloss missing required column(s): …")`.
- For each row: strip; skip if any of lemma/pos/gloss_ru empty after strip.
- Key = `(lemma.lower(), pos)` (POS not lowercased beyond strip; same as overrides).
- First-wins on duplicate keys.
- Return `dict[tuple[str, str], str]`.

Rewrite signatures:

```python
def select_gloss(
    index: dict[str, list[tuple[str, list[str]]]],
    lemma: str,
    spine_pos: str,
    overrides: dict[tuple[str, str], str],
    kaikki_index: dict[tuple[str, str], str],
) -> tuple[str, str] | None:
```

Precedence (locked):

1. Override `(lemma.strip().lower(), spine_pos.strip())` non-empty → `("…", "override")`
2. Else `kaikki_index` exact same key with non-empty gloss → `("…", "kaikki")`
3. Else existing FreeDict `_select_indexed` / slash_variant path → `pos` | `lemma_fallback` | `slash_variant`
4. Else `None`

`overrides` and `kaikki_index` are required (may be empty dicts); no `None` defaults.

MUST NOT: kaikki slash-part walk; kaikki cross-POS / lemma-only fallback.

```python
def join_enrichment(
    spine_rows: Sequence[tuple[str, str, str, str]],
    gloss_index: dict[str, list[tuple[str, list[str]]]],
    pairs: Sequence[dict[str, str]],
    overrides: dict[tuple[str, str], str],
    kaikki_index: dict[tuple[str, str], str],
) -> tuple[list[GlossRow], list[ExampleRow], int, int, int, int, int]:
```

Return order: `(gloss_rows, example_rows, gloss_match_pos, gloss_match_lemma_fallback, gloss_match_slash_variant, gloss_match_override, gloss_match_kaikki)`.

`write_artifacts` gains kw-only `gloss_match_kaikki: int` after `gloss_match_override`; manifest includes `"gloss_match_kaikki": gloss_match_kaikki`.

`EnrichBuildResult` gains `gloss_match_kaikki: int` immediately after `gloss_match_override`.

`GlossRow.match_kind` comment: `"pos" | "lemma_fallback" | "slash_variant" | "override" | "kaikki"`.

FreeDict POS alias map remains `POS_ALIASES` in `model.py` (complete set already includes `modal auxiliary`→`v` and the standard open-class map)—do not invent a second map.

Verify: pytest for override > kaikki > FreeDict; kaikki miss → FreeDict (including slash lemmas); no kaikki hit invents `lemma_fallback` from kaikki; five-kind sum equals `gloss_row_count`.

#### Step 4: Bundle production CSV + docs

1. Operator/CI runs:

```bash
python -m anki_decks.enrichment.gloss_extract \
  --kaikki <local-kaikki-en.jsonl> \
  --spine data/spine/spine.csv \
  --output src/anki_decks/enrichment/kaikki-en-ru-gloss.csv
```

2. Update `pins.json` sha256 to match that file. PR description MUST record the kaikki dump basename + sha256 used for regeneration (not a second enrichment pin).

3. Replace enrichment gloss paragraphs in repo-root `NOTICE` and matching `NOTICE_TEXT` with exactly:

```text
FreeDict eng-rus — CC BY-SA 3.0 (WikDict/Wiktionary-derived); attribution required;
ShareAlike obligations may apply to adapted enrichment gloss data. FreeDict is the
fallback gloss source when the kaikki-derived gloss extract misses an identity.
Primary learner RU glosses come from a filtered EN→RU extract of Wiktionary data via
kaikki.org / wiktextract (CC BY-SA 4.0; GFDL also applies upstream). Attribute
Wiktionary/kaikki when redistributing those gloss strings. The joined gloss.csv may
mix kaikki-primary and FreeDict-fallback rows; match_kind records which source won.
Example sentences come from pinned Tatoeba weekly exports
(sentences_detailed + links) under CC BY 2.0 FR; attribute Tatoeba and the
per-sentence author usernames carried on example rows. Do not omit attribution
when redistributing example text.

Inflectional forms come from a filtered extract of Wiktionary data via
kaikki.org / wiktextract (CC BY-SA; GFDL also applies upstream). Attribute
Wiktionary/kaikki when redistributing forms text.
```

4. README gloss bullets MUST state: primary RU gloss = package-bundled kaikki extract; FreeDict = fallback; regenerate with `python -m anki_decks.enrichment.gloss_extract`; overrides may force pedagogical goldens.

Verify: pin sha matches file; `NOTICE` bytes == `NOTICE_TEXT`; `rg` README for kaikki gloss + FreeDict fallback; golden override rows present in `gloss_overrides.csv`.

#### Step 5: Full gate

```bash
uv run ruff check src tests
uv run ruff format --check src tests
uv run ty check
uv run pytest -q
openspec validate add-kaikki-primary-gloss
```

### 6. Verification Commands & Regression Tests

```bash
uv run ruff check src tests
uv run ruff format --check src tests
uv run ty check
uv run pytest -q
```

Success criteria locked by specs:

- Five pins including `kaikki_gloss` empty-URL bundle + wheel force-include
- Precedence override → kaikki exact → FreeDict → drop (no kaikki slash / lemma_fallback)
- `match_kind=kaikki` counted in `enrichment.v4` manifest; five kind counters sum to `gloss_row_count`
- Extract accumulates all RU `translations[].word` with `lang_code == "ru"`, ranks with demotion then sense frequency
- Golden overrides for `act`/`do`/`achieve`; FreeDict ranking still works on fallback path
- No raw kaikki dump required for `enrich build --offline` with warm/bundled pins
