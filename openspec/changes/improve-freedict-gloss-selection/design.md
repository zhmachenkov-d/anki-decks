# Technical Design: Improve FreeDict gloss selection

- **Status:** In Review
- **Target Release:** next enrichment PR

---

## Part 1: Feature Architecture (FeatureRange)

### 1. Heilmeier Catechism & Problem Context

1. **What are we trying to do?** Make RU glosses on cards learner-correct for common failures: broken modal aliases, wrong FreeDict senses, and unpedagogical first quotes—without changing the gloss source pin.
2. **How is it done today, and what are the limits of current practice?** `load_freedict_gloss_index` keeps only `quotes[0]`. `POS_ALIASES` has no `modal auxiliary`, so those rows `lemma_fallback` to the first entry (often noun/proper name). Entry order in FreeDict is not pedagogical.
3. **What is new in our approach and why do we think it will succeed?** Three stacked selectors: (0) extend aliases, (1) keep all quotes and pick by a deterministic demotion score, (2) a tiny package CSV override that wins and can retain rows FreeDict cannot. TEI inspection shows many needed glosses already exist later in the same entry.
4. **Who cares? If we are successful, what difference will it make?** After rebuild, notes and `.apkg` show usable A1–B1 glosses for known failure lemmas; override/match counters make remaining junk triageable.
5. **What are the risks?** Ranker heuristics can demote a valid short gloss or fail to promote the intended sense; override CSV can grow into a shadow dictionary if undisciplined.
6. **How much will it cost?** Stdlib-only. Slightly larger FreeDict index (all quotes). No new pins or network.
7. **How long will it take?** One enrichment-focused PR (selector + CSV + tests + schema bump).
8. **What are the mid-term and final "exams" to check for success?** `uv run ruff check`, `uv run ruff format --check`, `uv run ty check`, `uv run pytest`. Unit tests assert `can`/`modal auxiliary` → ranked `мочь` with `pos`; `like`/`verb` prefers `нравиться` over `лайкать`; override `will`/`modal auxiliary` → `будет` with `override`. Manifest `schema_version` is `enrichment.v3` and includes `gloss_match_override`.

### 2. System Architecture & Component Interaction

```text
  spine (lemma, pos)
           |
           v
  +--------------------+
  | gloss_overrides.csv| --hit--> match_kind=override --> gloss.csv
  +---------+----------+
            | miss
            v
  FreeDict index orth -> [(fd_pos, [quotes...]), ...]
            |
            +-- exact orth: POS alias then first entry
            |         |
            |         v
            |   rank_quotes(quotes) --> gloss
            |   match_kind pos | lemma_fallback
            |
            +-- slash parts (unchanged order) --> rank_quotes
            |   match_kind slash_variant
            |
            +-- miss --> drop row
```

- **Component Responsibilities:** `load_gloss_overrides` owns CSV parsing. `rank_quotes` owns demotion scoring. `load_freedict_gloss_index` stores full quote lists. `select_gloss` owns override-then-FreeDict order and match kinds (slash path always records `slash_variant`). `join_enrichment` / `write_artifacts` own the fourth counter and `enrichment.v3`. `pyproject.toml` force-includes the override CSV in the wheel.
- **Protocol & API Contracts:** `select_gloss` returns `tuple[str, str] | None` with kinds `pos` | `lemma_fallback` | `slash_variant` | `override`. FreeDict index type becomes `dict[str, list[tuple[str, list[str]]]]`. `join_enrichment(..., overrides) -> tuple[list[GlossRow], list[ExampleRow], int, int, int, int]` (pos, lemma_fallback, slash_variant, override counts).

### 3. Decisions & Trade-offs Weighed

- **Decision 1: Stay on FreeDict; defer kaikki**
  - **Rationale:** Operator chose layers 0–2; better quotes often already in TEI.
  - **Trade-off:** Sense model remains shallow.
  - **Alternatives Considered:** Primary gloss from kaikki now.

- **Decision 2: Demotion ranker, not ML**
  - **Rationale:** Deterministic, offline, stdlib, testable.
  - **Trade-off:** Will not fix all polysemes; overrides cover the rest.
  - **Alternatives Considered:** LLM rewrite; frequency corpora.

- **Decision 3: Distinct `override` match kind + `enrichment.v3`**
  - **Rationale:** Triage and sum integrity with a new counter.
  - **Trade-off:** Stale enrich dirs until rebuild; schema bump.
  - **Alternatives Considered:** Fold overrides into `pos`.

- **Decision 4: Thin seeded override CSV only**
  - **Rationale:** Avoid a hand-maintained dictionary; seed only lemmas the ranker cannot fix.
  - **Trade-off:** Some bad glosses remain until future seeds or Change B.
  - **Alternatives Considered:** Large curated gloss dump.

---

## Detailed Implementation Plan

### 4. Target Scope & File Boundary Allowlist

- **New Files to Create:**
  - `src/anki_decks/enrichment/gloss_overrides.csv` — seeded `(lemma,pos,gloss_ru)` overrides (exact rows in Step 3 only; do not add more rows in this change)
  - (tests only) additional cases inside existing test modules; no new production modules
- **Existing Files to Modify:**
  - `src/anki_decks/enrichment/model.py` — `SCHEMA_VERSION`, `POS_ALIASES`, `GlossRow` kind comment, `EnrichBuildResult.gloss_match_override`
  - `src/anki_decks/enrichment/ingest.py` — index shape, `rank_quotes`, overrides load, `select_gloss`, join/write/build counters
  - `pyproject.toml` — add one `force-include` mapping for `gloss_overrides.csv` next to existing enrichment resource lines (no new package dependencies)
  - `tests/test_enrichment_join.py` — ranker, alias, override, counter tests; update index fixtures to quote lists; every `join_enrichment` unpack
  - `tests/test_enrichment_build.py` — `enrichment.v3`, `gloss_match_override`, golden + `write_artifacts` kwargs
- **Explicitly Prohibited Files:**
  - `src/anki_decks/notes/**`, `src/anki_decks/pack/**`, `src/anki_decks/qa/**`, `src/anki_decks/spine/**`
  - `NOTICE`, `pins.json`, Tatoeba/morph pin bytes
  - `openspec/specs/**` (sync on archive)
  - Adding third-party packages to `pyproject.toml` `dependencies` / `dependency-groups`

### 5. Step-by-Step Execution Logic

#### Step 0: Schema, aliases, result field

In `model.py`:

- Set `SCHEMA_VERSION = "enrichment.v3"`.
- Add to `POS_ALIASES`: `"modal auxiliary": "v"`.
- Change `GlossRow.match_kind` comment to `# "pos" | "lemma_fallback" | "slash_variant" | "override"`.
- Add `gloss_match_override: int` to `EnrichBuildResult` immediately after `gloss_match_slash_variant`.

No other model fields.

#### Step 1: Demotion constants and `rank_quotes`

In `ingest.py`, add module-level frozensets (normalized forms: see below):

```python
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
```

Add helpers (module-private):

```python
def _strip_stress(text: str) -> str:
    # Remove FreeDict stress mark U+0301 only. Do NOT drop all Mn (that turns й→и, ё→е).
    return text.replace("\u0301", "")
```

```python
def _normalize_quote(text: str) -> str:
    return _strip_stress(text).casefold()
```

```python
def _has_cyrillic(text: str) -> bool:
    return any("\u0400" <= c <= "\u04FF" for c in text)
```

```python
def _looks_proper_name(text: str) -> bool:
    s = _strip_stress(text)
    return re.fullmatch(r"[А-ЯЁ][а-яё]+(?:-[А-ЯЁа-яё]+)*", s) is not None
```

```python
def rank_quotes(quotes: Sequence[str]) -> str:
```

Behavior of `rank_quotes`:

1. If `quotes` is empty, raise `SchemaError("empty gloss quotes")`. Callers MUST NOT pass empty lists; the FreeDict loader MUST only append when `quotes` is non-empty (same `if orth and quotes:` gate as today).
2. For each quote at index `i`, compute score (int):
   - start at `0`
   - if not `_has_cyrillic(quote)`: add `1000`
   - `norm = _normalize_quote(quote)`
   - if `norm in _DEMOTE_EXACT`: add `100`
   - if any(`norm.startswith(p)` for `p` in `_DEMOTE_PREFIXES`): add `50`
   - if `_looks_proper_name(quote)`: add `20`
   - add `len(quote) // 40`
3. Return the quote with minimum `(score, i)` (stable: earlier wins ties).

Export `rank_quotes` for unit tests the same way other ingest helpers are imported in tests today (direct module import).

#### Step 1b: Wheel force-include

In `pyproject.toml` under `[tool.hatch.build.targets.wheel.force-include]`, add exactly:

```toml
"src/anki_decks/enrichment/gloss_overrides.csv" = "anki_decks/enrichment/gloss_overrides.csv"
```

Place it immediately after the `morph-en-forms.csv` line. Do not change any other `pyproject.toml` keys.

#### Step 2: FreeDict index stores all quotes

Change `load_freedict_gloss_index` return type to `dict[str, list[tuple[str, list[str]]]]`.

Where today it does `index.setdefault(orth.lower(), []).append((pos.lower(), quotes[0]))`, instead append `(pos.lower(), quotes)` with the full non-empty `quotes` list (same cit/lang filtering as now). Keep the `if orth and quotes:` gate so empty quote lists never enter the index. Do not rank at load time.

Update `_select_indexed`:

```python
def _select_indexed(
    entries: list[tuple[str, list[str]]], spine_pos: str
) -> tuple[str, str]:
```

- Same POS-alias loop; on match return `(rank_quotes(quotes), "pos")`.
- Else return `(rank_quotes(entries[0][1]), "lemma_fallback")`.

#### Step 3: Override CSV

Create `src/anki_decks/enrichment/gloss_overrides.csv` with header `lemma,pos,gloss_ru` and **exactly** these data rows (UTF-8, `\n` line endings, no BOM):

```text
will,modal auxiliary,будет
the,determiner,определённый артикль
able,adjective,способный
abandoned,adjective,покинутый
about,adverb,около
about,preposition,о
light,adjective,лёгкий
mean,verb,значить
set,noun,набор
set,verb,устанавливать
run,verb,бежать
watch,noun,часы
watch,verb,смотреть
```

Add:

```python
def load_gloss_overrides() -> dict[tuple[str, str], str]:
```

- Read package resource `anki_decks.enrichment` / `gloss_overrides.csv` via `importlib.resources` (same style as `pins.json`).
- `csv.DictReader`, require header fields `lemma`, `pos`, `gloss_ru`.
- Skip rows where any of the three is empty after strip.
- Key `(lemma.strip().lower(), pos.strip())` → `gloss_ru.strip()`. Spine POS strings are not lowercased (match living spine values such as `modal auxiliary`).
- First-wins on duplicate keys.
- Missing resource or wrong header → `SchemaError` with a clear message.

#### Step 4: `select_gloss`

```python
def select_gloss(
    index: dict[str, list[tuple[str, list[str]]]],
    lemma: str,
    spine_pos: str,
    overrides: dict[tuple[str, str], str] | None = None,
) -> tuple[str, str] | None:
```

Logic:

1. `overrides = overrides or {}`.
2. `key = (lemma.strip().lower(), spine_pos.strip())`. If `key` in `overrides` and `overrides[key]` is non-empty after strip: return `(overrides[key].strip(), "override")`.
3. Else exact-orth path using `_select_indexed` → kinds `pos` / `lemma_fallback`.
4. Else slash-variant path: for each non-empty part, call `_select_indexed`, **discard** the inner kind, and return `(gloss, "slash_variant")` on the first hit. Never propagate `pos` / `lemma_fallback` from `_select_indexed` on the slash path.
5. Else `None`.

`build_enrichment` MUST pass `load_gloss_overrides()`. Unit tests that do not exercise overrides MUST pass `{}`.

#### Step 5: Join, write, build

Change `join_enrichment` to this signature and return type:

```python
def join_enrichment(
    spine_rows: Sequence[tuple[str, str, str, str]],
    gloss_index: dict[str, list[tuple[str, list[str]]]],
    pairs: Sequence[dict[str, str]],
    overrides: dict[tuple[str, str], str],
) -> tuple[list[GlossRow], list[ExampleRow], int, int, int, int]:
```

Return order: `(gloss_rows, example_rows, gloss_match_pos, gloss_match_lemma_fallback, gloss_match_slash_variant, gloss_match_override)`.

- Pass `overrides` into every `select_gloss` call.
- Initialize `gloss_match_override = 0`.
- Four explicit kind branches (`pos`, `lemma_fallback`, `slash_variant`, `override`); any other kind → `raise SchemaError(f"invalid gloss match kind: {kind}")`.
- Forms stay outside this return (still via `attach_forms` / `build_enrichment` as today).

Unpack sites that MUST gain the sixth value (and four-way sum where asserted):

- `build_enrichment` in `ingest.py` (today unpacks five gloss counters as `g_pos, g_fb, g_slash`)
- every `join_enrichment(` call in `tests/test_enrichment_join.py` and `tests/test_enrichment_build.py` (including golden join and `test_join_counts_slash_not_as_fallback`); assert sums include `g_override` wherever a three-way sum exists today

`write_artifacts`: add keyword-only `gloss_match_override: int` after `gloss_match_slash_variant`; manifest key `"gloss_match_override"`; schema via `SCHEMA_VERSION` (`enrichment.v3`).

`build_enrichment`: `overrides = load_gloss_overrides()` once; pass into join; thread `gloss_match_override` into `write_artifacts` and `EnrichBuildResult`.

#### Step 6: Tests

In `tests/test_enrichment_join.py`:

- Update any hand-built indexes from `(pos, gloss_str)` to `(pos, [gloss_str, ...])`.
- Pass `overrides={}` into every existing `join_enrichment` / `select_gloss` call that does not test overrides.
- `test_rank_quotes_prefers_nravitsya_over_like_slang`: `rank_quotes(["лайкать", "нравиться"])` → `"нравиться"`.
- `test_rank_quotes_demotes_vezde`: `rank_quotes(["везде", "за границей"])` → `"за границей"`.
- `test_rank_quotes_demotes_stressed_like_slang`: `rank_quotes(["ла́йкать", "нра́виться"])` → `"нра́виться"` (stress-stripped demote).
- `test_modal_auxiliary_aliases_to_verb`: index `{"can": [("n", ["бидон"]), ("v", ["мочь", "уметь"])]}`; `select_gloss(..., "can", "modal auxiliary", {})` → `("мочь", "pos")`.
- `test_override_precedes_freedict`: overrides `{("will", "modal auxiliary"): "будет"}`; index has will verb quotes; result `("будет", "override")`.
- `test_override_without_freedict`: empty index, same override → `("будет", "override")`.
- `test_join_counts_override`: `join_enrichment` with one override-only spine row and `pairs=[]`; assert counters `(0, 0, 0, 1)` and four-way sum equals `len(gloss_rows)`.

In `tests/test_enrichment_build.py`:

- In offline golden build asserts: `schema_version == "enrichment.v3"`, `result.gloss_match_override == 0`, `manifest["gloss_match_override"] == 0`, and `gloss_match_pos + gloss_match_lemma_fallback + gloss_match_slash_variant + gloss_match_override == gloss_row_count`.
- Update `test_manifest_records_slash_variant` to pass `gloss_match_override=0` into `write_artifacts` and include that key in the four-way sum assert (keep slash counter `1`).
- Replace every hard-coded `enrichment.v2` assertion with `enrichment.v3`.

Do not regenerate full-corpus `data/enrich` in tests; offline fixtures only.

### 6. Verification Commands & Regression Tests

```bash
uv run ruff check src/anki_decks/enrichment tests/test_enrichment_join.py tests/test_enrichment_build.py
uv run ruff format --check src/anki_decks/enrichment tests/test_enrichment_join.py tests/test_enrichment_build.py
uv run ty check
uv run pytest tests/test_enrichment_join.py tests/test_enrichment_build.py -q
uv run pytest
openspec validate improve-freedict-gloss-selection
```
