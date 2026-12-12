# Technical Design: Add forms enrichment (kaikki-derived morph extract)

- **Status:** In Review
- **Target Release:** post-Phase-6 gap fill (forms field)

---

## Part 1: Feature Architecture (FeatureRange)

### 1. Heilmeier Catechism & Problem Context

1. **What are we trying to do?** Fill note field `forms` with inflectional forms from a pinned, kaikki-derived filtered morph comma-CSV during enrich→notes, leaving `gender` empty for English.
2. **How is it done today, and what are the limits of current practice?** Enrich writes gloss+examples only; notes hard-code `forms=""` / `gender=""`. Living enrichment spec bans kaikki dumps. Full kaikki English JSONL is multi-GB—unsuitable as a runtime pin.
3. **What is new in our approach and why do we think it will succeed?** Mirror FreeDict/Tatoeba layering: package-bundled filtered comma-CSV pin (`morph_forms`, empty URL → copy into cache even under `--offline`), join onto gloss-retained identities → always-written `forms.csv`; notes collapse like gloss segments. No new deps; offline fixtures.
4. **Who cares? If we are successful, what difference will it make?** Cards show irregular/inflected forms; QA `notes_empty_forms` becomes a real coverage signal instead of always ≈100%.
5. **What are the risks?** Morph POS mismatch with spine → single-POS lemma fallback only (multi-POS miss → empty). Huge kaikki for regenerating the extract → one-shot offline tool + commit only the filtered CSV. Sense-noisy forms (accepted; same bar as FreeDict glosses). **Breaking:** existing `data/enrich/` without `forms.csv` fails `notes build` until re-enrich.
6. **How much will it cost?** Filtered CSV for ~10k spine lemmas is MB-scale in the wheel; CI uses tiny fixtures; zero LLM; no third-party deps.
7. **How long will it take?** One implementation PR after review unlocks tasks.
8. **What are the mid-term and final "exams" to check for success?** Pytest goldens for forms join + notes collapse; offline morph cache/bundle tests; pipeline fixture still green; `ruff` / `ty` / `pytest` green; NOTICE documents Wiktionary/kaikki CC BY-SA.

### 2. System Architecture & Component Interaction

```text
  package: anki_decks/enrichment/morph-en-forms.csv
           |
           |  cache miss + empty URL (before offline fatal)
           v
  data/cache/enrichment/morph-en-forms.csv
           |
  data/spine/spine.csv ----+
           |               |
           v               v
  +------------------+   join gloss + examples + forms
  | FreeDict / Tatoeba| --------------------------------+
  +------------------+                                  |
                                                        v
                              data/enrich/{gloss,examples,forms}.csv
                              manifest.json (+ forms_row_count) NOTICE
                                                        |
                                                        v
                              notes build → notes.csv forms field
                              (gender always "")
```

- **Component Responsibilities:**
  - `pins.json` — add `morph_forms` pin (empty URL, bundled CSV).
  - `morph_extract.py` — offline regenerator: local kaikki JSONL → filtered CSV with spine POS labels (not called by `enrich build`).
  - `ingest.py` — reorder `ensure_cached` for empty URL; `load_morph_index`; `attach_forms`; write `forms.csv`.
  - `notes/map.py` — load `forms.csv`; collapse into note `forms`; keep `gender=""`.
  - NOTICE / README — Wiktionary/kaikki attribution; known-limitations update; breaking re-enrich note.
- **Protocol & API Contracts:**
  - `build_enrichment` still public; result gains `forms_row_count: int`, `forms_match_pos: int`, `forms_match_lemma_fallback: int`.
  - Morph CSV header exactly `lemma,pos,forms` (stdlib `csv` excel dialect, UTF-8, `lineterminator="\n"`).
  - `SchemaError` pin guard message exactly: `pins must include freedict, tatoeba_sentences_detailed, tatoeba_links, and morph_forms`
  - New/extended errors:
    - enrich load: `morph missing required column(s): {comma-separated}`
    - notes load: `forms missing required column(s): {comma-separated}`
    - `bundled pin missing: {filename}` when empty-URL pin cannot be read from package
  - Empty-URL pins: in `ensure_cached`, after cache miss/mismatch handling, attempt package-bundle copy **before** raising offline `MissingSourceError` (see Step 2). Non-empty URL pins unchanged.
  - Replace order: `gloss.csv` → `examples.csv` → `forms.csv` → `manifest.json` → `NOTICE`.
  - Consumers of enrichment dirs must tolerate required `forms.csv` + new manifest keys under still-named `enrichment.v1`.

### 3. Decisions & Trade-offs Weighed

- **Decision 1: Package-bundled filtered comma-CSV, not raw kaikki dump / not HTTPS morph**
  - **Rationale:** Operator-approved; CI/offline; living spec dump ban stays for raw dumps.
  - **Trade-off:** Re-pin requires regenerating CSV from a local kaikki dump via `morph_extract`.
  - **Alternatives Considered:** Full dump pin; HTTPS-hosted extract only.

- **Decision 2: Leave `gender` empty**
  - **Rationale:** Operator-approved; English grammatical gender almost never applicable.
  - **Trade-off:** `notes_empty_gender` stays ≈100%.
  - **Alternatives Considered:** Populate rare Wiktionary gender tags.

- **Decision 3: Forms join onto gloss-retained rows; POS hit, else single-POS lemma fallback only**
  - **Rationale:** Avoids attaching noun forms onto verb cards when morph has multiple POS.
  - **Trade-off:** Multi-POS morph without exact spine POS → empty forms (accepted).
  - **Alternatives Considered:** Always-first lemma fallback (rejected: false morphology); POS-only with no fallback.

- **Decision 4: Notes forms collapse = pedagogy-ordered `{pos}: {forms}` segments**
  - **Rationale:** Mirrors gloss UX; multi-POS lemmas stay readable.
  - **Trade-off:** Longer card backs for multi-POS.
  - **Alternatives Considered:** First non-empty POS only; bare comma list without POS tags.

- **Decision 5: No new third-party dependencies**
  - **Rationale:** Project bar; stdlib `json` line reader enough for extract tool.
  - **Trade-off:** Extract tool is a thin custom JSONL filter, not wiktextract.
  - **Alternatives Considered:** Depend on wiktextract (heavy).

- **Decision 6: Keep `enrichment.v1` / `notes.v1` schema versions; additive keys; breaking notes input**
  - **Rationale:** Additive `forms.csv` + counters under same schema_version strings; one required re-enrich beats dual-path loaders.
  - **Trade-off:** Pre-change enrich dirs fail `notes build` until rebuilt.
  - **Alternatives Considered:** Soft-migrate missing `forms.csv`; bump to `enrichment.v2`.

- **Decision 7: Normalize morph POS to spine labels at extract time**
  - **Rationale:** Avoid FreeDict-style alias mismatch (`adj` vs `adjective`) driving false fallbacks.
  - **Trade-off:** Extract must map kaikki POS → spine vocabulary; unmapped POS rows dropped.
  - **Alternatives Considered:** Runtime POS_ALIASES at join (rejected: aliases are FreeDict-oriented abbreviations).

---

## Detailed Implementation Plan

### 4. Target Scope & File Boundary Allowlist

- **New Files to Create:**
  - `src/anki_decks/enrichment/morph-en-forms.csv` — production filtered morph extract (committed; hatch force-include; real kaikki-derived, not fixture-only)
  - `src/anki_decks/enrichment/morph_extract.py` — offline regenerator module (stdlib only)
  - `tests/fixtures/enrichment/morph/morph-en-forms.csv` — tiny fixture CSV for tests
- **Existing Files to Modify:**
  - `src/anki_decks/enrichment/pins.json` — add `morph_forms` pin
  - `src/anki_decks/enrichment/model.py` — `FormRow`, `FORMS_REQUIRED_COLUMNS`, `NOTICE_TEXT`, `EnrichBuildResult` forms counters
  - `src/anki_decks/enrichment/ingest.py` — empty-URL bundle before offline miss; `load_morph_index`; `attach_forms`; write `forms.csv`; pin guard
  - `src/anki_decks/enrichment/__init__.py` — leave `__all__` unchanged (result fields accessed via EnrichBuildResult attributes in tests, not re-exports)
  - `src/anki_decks/notes/model.py` — `FORMS_REQUIRED_COLUMNS`; `NotesBuildResult.forms_row_count`
  - `src/anki_decks/notes/map.py` — `load_forms`, collapse forms, manifest `forms_row_count`, require `forms.csv`
  - `tests/test_enrichment_build.py`, `tests/test_enrichment_cache.py`, `tests/test_enrichment_join.py` — morph pin + bundle-copy + forms goldens (extend existing files; no new test module)
  - `tests/test_notes_map.py`, `tests/test_notes_build.py` — forms layer fixtures + expectations
  - `tests/test_pipeline_build.py` — morph pin in enrich pin helper + cache seed only (bundle-copy covered in `test_enrichment_cache.py`)
  - `tests/test_qa_report.py` / qa fixtures — do not modify (schema unchanged; empty-forms counts still valid)
  - `pyproject.toml` — hatch force-include for `morph-en-forms.csv`
  - `NOTICE` — morph/Wiktionary CC BY-SA (+ GFDL note)
  - `README.md` — morph bundle note; breaking re-enrich; known limitations (gender still empty)
- **Explicitly Prohibited Files:**
  - `src/anki_decks/spine/**`, `src/anki_decks/pack/**`, `src/anki_decks/qa/**` (except if a test-only fixture path under tests), `src/anki_decks/cli.py` unless help text is broken (prefer README)
  - `.github/**`, CI workflows, LexiCore, audio, living `openspec/specs/**` (archive sync later)
  - New third-party dependencies in `pyproject.toml`
  - Committing raw kaikki dumps under `data/` or the package

### 5. Step-by-Step Execution Logic

#### Step 0: Implement `morph_extract` module first, then produce production CSV (merge gate)

Implement Step 0a (`morph_extract.py`) before Step 0b. Numbering: do not start pins/NOTICE until 0b sha256 exists.

**0a.** Create `src/anki_decks/enrichment/morph_extract.py` + `python -m` entry (`if __name__ == "__main__"`) with argparse `--kaikki`, `--spine`, `--output` (all Path, required). Exit 0 / exit 1 with `error: ...`. Not wired into `anki-decks` CLI. Algorithm constants and logic are those listed under 0b item 3 (same module).

**0b.** Produce production file:

1. Obtain a local kaikki English JSONL (operator machine). Do **not** commit the dump.
2. Run:

```bash
uv run python -m anki_decks.enrichment.morph_extract \
  --kaikki /path/to/kaikki-en.jsonl \
  --spine data/spine/spine.csv \
  --output src/anki_decks/enrichment/morph-en-forms.csv
```

3. Extract algorithm (locked):
   - `MAX_JSONL_LINE_BYTES = 8 * 1024 * 1024`; skip/fail lines exceeding (raise `SystemExit` with `error: kaikki line exceeds max bytes`).
   - Spine lemmas: set of lowercased non-empty `lemma` from `spine.csv`.
   - For each JSONL object: skip unless `lang_code == "en"`.
   - lemma = `str(obj.get("word","")).strip().lower()`; skip if not in spine lemmas.
   - Raw pos = `str(obj.get("pos","")).strip()`; map via `KAIKKI_POS_TO_SPINE` exact dict in `morph_extract.py`:

```python
KAIKKI_POS_TO_SPINE = {
    "noun": "noun",
    "verb": "verb",
    "adj": "adjective",
    "adjective": "adjective",
    "adv": "adverb",
    "adverb": "adverb",
    "pron": "pronoun",
    "pronoun": "pronoun",
    "prep": "preposition",
    "preposition": "preposition",
    "conj": "conjunction",
    "conjunction": "conjunction",
    "det": "determiner",
    "determiner": "determiner",
    "num": "number",
    "numeral": "number",
    "number": "number",
    "particle": "particle",
    "interjection": "interjection",
    "prefix": "prefix",
    "suffix": "suffix",
}
```

   - Build `spine_pos_by_lemma: dict[str, set[str]]` while reading spine. Mapped pos must be a member of `spine_pos_by_lemma[lemma]`; if unmapped, empty, or not attested for that lemma → skip entry. Do **not** use a global POS allowlist alone.
   - Forms from `obj.get("forms")` list of dicts: `form` strip; skip empty; skip `form.lower()==lemma`; let `tags = el.get("tags")`; if `tags` is not a `list`, treat as `[]`; skip if tags intersects `{"table-tags","inflection-template","class"}`; dedupe case-sensitive preserving order; cap `MAX_FORMS_PER_ROW = 12`; join with `", "`.
   - Emit stdlib CSV `lemma,pos,forms`; sort by `(lemma, pos)`; first wins on duplicate keys; `lineterminator="\n"`.
4. Merge gate: production file MUST be kaikki-derived for the current `data/spine/spine.csv` (not a copy of the tiny test fixture). `sha256sum` → `pins.json`. Do not merge with fixture-only production blob.

#### Step 1: Model + NOTICE + pins

```python
FORMS_REQUIRED_COLUMNS = ("lemma", "pos", "forms")

@dataclass(frozen=True, slots=True)
class FormRow:
    lemma: str
    pos: str
    forms: str
    match_kind: str  # "pos" | "lemma_fallback"

@dataclass(frozen=True, slots=True)
class EnrichBuildResult:
    spine_row_count: int
    gloss_row_count: int
    gloss_match_pos: int
    gloss_match_lemma_fallback: int
    example_row_count: int
    forms_row_count: int
    forms_match_pos: int
    forms_match_lemma_fallback: int
    output_dir: Path
```

NOTICE append (after Tatoeba paragraph):

```text
Inflectional forms come from a filtered extract of Wiktionary data via
kaikki.org / wiktextract (CC BY-SA; GFDL also applies upstream). Attribute
Wiktionary/kaikki when redistributing forms text.
```

Repo-root `NOTICE` MUST match `NOTICE_TEXT` bytes.

Append pin (filename/sha256 from Step 0):

```json
{
  "id": "morph_forms",
  "filename": "morph-en-forms.csv",
  "url": "",
  "sha256": "<STEP0>",
  "license": "CC BY-SA 4.0",
  "attribution": "Filtered EN morph extract from Wiktionary via kaikki.org / wiktextract; attribute Wiktionary/kaikki"
}
```

```toml
"src/anki_decks/enrichment/morph-en-forms.csv" = "anki_decks/enrichment/morph-en-forms.csv"
```

#### Step 2: `ensure_cached` control flow (locked order)

Rewrite `ensure_cached` body to this order (no other branches):

1. `cache_dir.mkdir(parents=True, exist_ok=True)`; `target = _cache_target(...)`.
2. If `target.exists()` and sha256 matches → return target.
3. If `target.exists()` and sha256 mismatches and `offline` → raise `ChecksumError` (existing message).
4. If `not pin.url`:
   - `bundled = resources.files("anki_decks.enrichment").joinpath(pin.filename)`
   - If not `bundled.is_file()` → `SchemaError(f"bundled pin missing: {pin.filename}")`.
   - `data = bundled.read_bytes()`; sha mismatch → `ChecksumError` (existing message).
   - Write `.tmp` + `os.replace` to target; return target.
5. If `not target.exists()` and `offline` → `MissingSourceError` (existing message). *(Unreachable for empty-URL pins that have a valid bundle; applies to HTTPS pins.)*
6. Else HTTPS download path unchanged (`empty download url` is dead for empty URL because step 4 handled it).

#### Step 3: Morph load + `attach_forms` + artifacts

```python
def load_morph_index(
    path: Path,
) -> tuple[dict[tuple[str, str], str], dict[str, list[tuple[str, str]]]]:
    # DictReader; missing cols → SchemaError(
    #   f"morph missing required column(s): {', '.join(missing)}")
    # For each row:
    #   lemma = strip.lower(); pos = strip; forms = strip
    #   skip if not lemma or not pos or not forms
    #   by_pos.setdefault((lemma, pos), forms)  # first wins
    #   by_lemma_rows: append (pos, forms) only if pos not yet seen for lemma
    # Return (by_pos, by_lemma_rows)
```

```python
def attach_forms(
    gloss_rows: list[GlossRow],
    by_pos: dict[tuple[str, str], str],
    by_lemma_rows: dict[str, list[tuple[str, str]]],
) -> tuple[list[FormRow], int, int]:
    form_rows: list[FormRow] = []
    match_pos = match_fb = 0
    for g in gloss_rows:
        key = (g.lemma, g.pos)  # gloss lemmas already lowercased
        if key in by_pos:
            form_rows.append(FormRow(g.lemma, g.pos, by_pos[key], "pos"))
            match_pos += 1
        else:
            rows = by_lemma_rows.get(g.lemma, [])
            if len(rows) == 1:
                form_rows.append(
                    FormRow(g.lemma, g.pos, rows[0][1], "lemma_fallback")
                )
                match_fb += 1
    return form_rows, match_pos, match_fb
```

Do **not** fold attach into `join_enrichment`.

`write_artifacts` signature gains `form_rows`, `forms_match_pos`, `forms_match_lemma_fallback`. After writing `examples_tmp`, write `forms_tmp = output_dir / "forms.csv.tmp"` with header `lemma,pos,forms` and rows `[r.lemma, r.pos, r.forms]` only (do **not** write `match_kind` to CSV). Manifest adds:

```python
"columns_forms": ["lemma", "pos", "forms"],
"forms_row_count": len(form_rows),
"forms_match_pos": forms_match_pos,
"forms_match_lemma_fallback": forms_match_lemma_fallback,
```

Replace order locked: `gloss.csv` → `examples.csv` → `forms.csv` → `manifest.json` → `NOTICE`.

Pin guard (literal):

```python
required = {
    "freedict",
    "tatoeba_sentences_detailed",
    "tatoeba_links",
    "morph_forms",
}
if len(pin_list) != 4 or {p.id for p in pin_list} != required:
    raise SchemaError(
        "pins must include freedict, tatoeba_sentences_detailed, "
        "tatoeba_links, and morph_forms"
    )
```

`build_enrichment` body after pin guard (locked):

```python
by_id = {p.id: p for p in pin_list}
freedict_path = ensure_cached(by_id["freedict"], cache_dir, offline=offline)
sentences_path = ensure_cached(
    by_id["tatoeba_sentences_detailed"], cache_dir, offline=offline
)
links_path = ensure_cached(by_id["tatoeba_links"], cache_dir, offline=offline)
morph_path = ensure_cached(by_id["morph_forms"], cache_dir, offline=offline)
spine_rows = load_spine(spine_path)
gloss_index = load_freedict_gloss_index(freedict_path)
pairs = derive_en_ru_pairs(
    load_tatoeba_sentences(sentences_path),
    load_tatoeba_links(links_path),
)
gloss_rows, example_rows, g_pos, g_fb = join_enrichment(
    spine_rows, gloss_index, pairs
)
by_pos, by_lemma_rows = load_morph_index(morph_path)
form_rows, f_pos, f_fb = attach_forms(gloss_rows, by_pos, by_lemma_rows)
output_dir.mkdir(parents=True, exist_ok=True)
write_artifacts(
    gloss_rows=gloss_rows,
    example_rows=example_rows,
    form_rows=form_rows,
    forms_match_pos=f_pos,
    forms_match_lemma_fallback=f_fb,
    pins=pin_list,
    output_dir=output_dir,
    spine_path=spine_path,
    spine_row_count=len(spine_rows),
    gloss_match_pos=g_pos,
    gloss_match_lemma_fallback=g_fb,
)
return EnrichBuildResult(
    spine_row_count=len(spine_rows),
    gloss_row_count=len(gloss_rows),
    gloss_match_pos=g_pos,
    gloss_match_lemma_fallback=g_fb,
    example_row_count=len(example_rows),
    forms_row_count=len(form_rows),
    forms_match_pos=f_pos,
    forms_match_lemma_fallback=f_fb,
    output_dir=output_dir,
)
```

#### Step 4: Notes mapping

Duplicate `FORMS_REQUIRED_COLUMNS = ("lemma", "pos", "forms")` in `notes/model.py`.

Add `forms_row_count: int` to `NotesBuildResult`.

```python
def load_forms(path: Path) -> dict[tuple[str, str], str]:
    # Mirror load_gloss exactly, reading "forms" instead of "gloss_ru".
    # Missing cols → SchemaError(
    #   f"forms missing required column(s): {', '.join(missing)}")
```

In `collapse_notes`, add parameter `forms: dict[tuple[str, str], str]`. After computing `all_pos` via `sorted(..., key=pos_sort_key)` (existing), set:

```python
form_segments = [
    f"{p}: {forms[(lemma, p)]}" for p in all_pos if (lemma, p) in forms
]
forms_field = "; ".join(form_segments)
# NoteRow(..., forms=forms_field, gender="")
```

In `build_notes`, after resolving enrich_dir:

```python
forms_path = enrich_dir / "forms.csv"
if not forms_path.is_file():
    raise SchemaError(f"missing enrichment file: {forms_path}")
forms = load_forms(forms_path)
# pass forms into collapse_notes
# write_artifacts / NotesBuildResult include forms_row_count=len(forms)
```

#### Step 5: Tests + README

Fixture file `tests/fixtures/enrichment/morph/morph-en-forms.csv` exact bytes:

```text
lemma,pos,forms
go,verb,"goes, went, gone"
sheep,noun,sheep
access,noun,accesses
access,adjective,more access
```

(Use stdlib csv quoting for the go row.) Cover: POS hit (`go,verb`), single-POS lemma fallback (gloss `sheep,verb` + morph noun-only), multi-POS miss (`access,verb` with noun+adjective morph), total miss.

Locked tests (extend existing modules):

- `test_enrichment_cache.py::test_offline_morph_cache_miss_copies_bundle` — monkeypatch `importlib.resources.files` so morph filename resolves to fixture path; cache empty; `offline=True`; assert cache file appears and sha matches.
- `test_enrichment_join.py` — `attach_forms` POS / single fallback / multi skip.
- `test_enrichment_build.py` — fourth pin; `forms.csv` golden; header-only when no morph hits; pin guard message.
- `test_notes_map.py` / `test_notes_build.py` — forms concat; missing `forms.csv`; missing columns; gender `""`.
- Update `_seed_enrich_dir` (or equivalent) to also write `forms.csv` from fixture bytes below (same morph fixture content is fine for notes e2e).
- Notes fixture `forms.csv` used by map/build tests (exact):

```text
lemma,pos,forms
go,verb,"goes, went, gone"
access,noun,accesses
access,verb,"accessed, accessing"
```

Expected note `forms` for lemma `access` with spine pos `noun,verb`: `noun: accesses; verb: accessed, accessing`. Expected for `go`: `verb: goes, went, gone`. Update `expected_notes.csv` / manifest `forms_row_count` accordingly (`forms_row_count=3` for this forms file).

- `test_pipeline_build.py` — `_enrich_pins` adds morph pin; seed morph in cache for happy path only.

README: forms from kaikki-filtered extract; gender still empty; re-run enrich once for `forms.csv`; morph package-bundled.

#### Step 6: (covered by Step 0a)

No additional work; `morph_extract` lands in Step 0a.

### 6. Verification Commands & Regression Tests

```bash
uv run ruff check
uv run ruff format --check
uv run ty check
uv run pytest
# optional operator smoke (warm FreeDict+Tatoeba caches; morph auto-bundles):
uv run anki-decks enrich build --offline
uv run anki-decks notes build
uv run anki-decks qa report
```

Success criteria: all commands above green; `data/enrich/forms.csv` exists after enrich; sample notes show non-empty `forms` where morph covers; `gender` column empty; NOTICE mentions kaikki/Wiktionary forms.
