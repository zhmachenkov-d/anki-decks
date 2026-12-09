# Technical Design: Add enrichment pipeline

- **Status:** In Review
- **Target Release:** ROADMAP Phase 2a

---

## Part 1: Feature Architecture (FeatureRange)

### 1. Heilmeier Catechism & Problem Context

1. **What are we trying to do?** Join Russian glosses (required) and optional EN–RU examples onto an existing spine CSV for a fixture-sized pilot, with separable artifacts and a NOTICE draft—no forms, no Anki pack yet.
2. **How is it done today, and what are the limits of current practice?** Spine ingest writes `spine.csv` only. Research names FreeDict + Tatoeba, but the package has no enrichment module, pins, join rules, or NOTICE.
3. **What is new in our approach and why do we think it will succeed?** Mirror the spine pattern: pins + cache + stdlib parse/join + layered CSV/manifest + offline fixtures. FreeDict `src.tar.xz` is small (~2.7 MiB download; ~32 MiB TEI inside; `MAX_DOWNLOAD_BYTES` 32 MiB) and TEI-parseable with `xml.etree`. Tatoeba weekly dumps are huge, so this change ships a **schema-stable pairs TSV pilot seed** (same columns a later full Tatoeba derive would emit) — not marketed as a redistributable Tatoeba dump.
4. **Who cares? If we are successful, what difference will it make?** Phase 3 note mapping gets gloss (+ optional example) without re-litigating source/license posture; ShareAlike boundaries stay file-separable from the spine.
5. **What are the risks?** FreeDict POS tags (`n`/`v`/…) differ from spine (`noun`/`verb`/…) — mitigated by an explicit alias map before POS match, then lemma fallback. Full TEI parse cost — acceptable for operator runs; tests use a tiny TEI; entry count capped. Pilot pairs mistaken for full Tatoeba — mitigated by `pairs_source=pilot_schema_seed`, honest pin license text, README, and NOTICE.
6. **How much will it cost?** One FreeDict download occasionally; bundled pairs seed is tiny; zero new runtime dependencies; no LLM tokens.
7. **How long will it take?** One focused implementation PR after review unlocks tasks.
8. **What are the mid-term and final "exams" to check for success?** Pytest goldens for gloss/examples plus manifest counter asserts; checksum/offline failure cases; `ruff check`, `ruff format --check`, `ty check`, `pytest` green; optional operator `anki-decks enrich build` against cached FreeDict + default spine.

### 2. System Architecture & Component Interaction

```text
  data/spine/spine.csv (read-only)
           |
           v
  +------------------+     FreeDict pin        +----------------------+
  | ensure_cached    | ----------------------> | download.freedict.org|
  | (freedict tar.xz)|                         | src.tar.xz + sha256  |
  +--------+---------+                         +----------------------+
           |
           |  tatoeba_pairs pin = copy bundled TSV -> cache (no network)
           v
  +------------------+     POS alias + join     +---------------------+
  | parse TEI gloss  | -----------------------> | gloss.csv           |
  | parse pairs TSV  |     optional examples    | examples.csv        |
  | build_enrichment | -----------------------> | manifest.json       |
  +--------+---------+                         | NOTICE (copy)       |
           |                                   +---------------------+
           v
  anki-decks enrich build [--spine] [--cache-dir] [--output-dir] [--offline]
  + repo-root NOTICE draft (also copied into output_dir)
```

- **Component Responsibilities:**
  - `pins.json` — FreeDict HTTPS pin + pilot pairs bundled pin metadata.
  - `data/tatoeba-en-ru-pairs.tsv` — package-bundled pilot pairs seed (Tatoeba export column schema).
  - `model.py` — dataclasses, constants, errors only.
  - `ingest.py` — cache/ensure, TEI gloss index, pairs load, join, artifact write, `build_enrichment` orchestration.
  - CLI — argparse `enrich` → `build` wiring into `build_enrichment(...)`.
  - `NOTICE` — NC intent + FreeDict BY-SA + pilot pairs honesty + spine pointers; copied into enrichment output on success.
- **Protocol & API Contracts:**
  - Public function: `build_enrichment(*, spine_path: Path, cache_dir: Path, output_dir: Path, offline: bool, pins: Sequence[Pin] | None = None) -> EnrichBuildResult`.
  - `pins=` override is **test-only**; production CLI never passes it (Decision 12).
  - Errors: `EnrichmentError` base; subclasses `ChecksumError`, `MissingSourceError`, `FetchError`, `SchemaError`. CLI maps any `EnrichmentError` to exit code `1` and one stderr line `error: {exc}`.
  - `ChecksumError` message: `checksum mismatch for pin {id} ({filename}): expected {expected_sha256}, got {actual_sha256}`.
  - `MissingSourceError` message: `missing cached source for pin {id}: {cache_path} (offline or unavailable)`.
  - `FetchError` message: `failed to download pin {id} from {url}: {reason}` where `reason` is one of `url not allowlisted`, `empty download url`, `redirect not allowed`, `response exceeds 33554432 bytes`, or the underlying OS/URL error string.
  - `SchemaError` message must be one of:
    - `unsafe pin filename: {filename}`
    - `pins must include freedict and tatoeba_pairs`
    - `spine file not found: {spine_path}`
    - `spine missing required column(s): {comma-separated names}`
    - `freedict archive missing eng-rus.tei`
    - `freedict tei exceeds max entries: {max_entries}`
    - `tatoeba pairs missing required column(s): {comma-separated names}`
  - Output headers exactly:
    - `gloss.csv` → `lemma,pos,gloss_ru,match_kind`
    - `examples.csv` → `lemma,pos,en_text,ru_text,en_id,ru_id,en_username,ru_username`
  - Manifest keys (exact): `schema_version` (`enrichment.v1`), `columns_gloss` (`["lemma","pos","gloss_ru","match_kind"]`), `columns_examples` (`["lemma","pos","en_text","ru_text","en_id","ru_id","en_username","ru_username"]`), `pins` (list of `{id,url,sha256,filename,license,attribution}` — `url` empty string for bundled tatoeba_pairs), `spine_basename` (`Path(spine_path).name` only), `spine_row_count`, `gloss_row_count`, `gloss_match_pos`, `gloss_match_lemma_fallback`, `example_row_count`, `pairs_source` (`"pilot_schema_seed"`).
  - Constants in `model.py`:
    - `SCHEMA_VERSION = "enrichment.v1"`
    - `ALLOWED_HOSTS = frozenset({"download.freedict.org"})`
    - `MAX_DOWNLOAD_BYTES = 32 * 1024 * 1024`
    - `MAX_TEI_ENTRIES = 200_000`
    - `TEI_NS = {"tei": "http://www.tei-c.org/ns/1.0"}`
    - `EXAMPLE_EN_MIN_LEN = 3`
    - `EXAMPLE_EN_MAX_LEN = 120`
    - `SPINE_REQUIRED_COLUMNS = ("lemma", "pos", "cefr", "provenance")`
    - `PAIRS_REQUIRED_COLUMNS = ("en_id", "ru_id", "en_text", "ru_text", "en_username", "ru_username")`
    - `PAIRS_SOURCE = "pilot_schema_seed"`
    - `POS_ALIASES` exact mapping (spine pos `.lower()` → FreeDict pos `.lower()`):

```python
POS_ALIASES: dict[str, str] = {
    "noun": "n",
    "verb": "v",
    "adjective": "adj",
    "adverb": "adv",
    "pronoun": "pronoun",
    "preposition": "preposition",
    "conjunction": "conjunction",
    "interjection": "interjection",
    "determiner": "determiner",
    "numeral": "numeral",
    "particle": "particle",
    "prefix": "prefix",
    "suffix": "suffix",
}
```

### 3. Decisions & Trade-offs Weighed

- **Decision 1: FreeDict `src.tar.xz` TEI, not dictd/slob** — stdlib `tarfile`+`lzma`+`ElementTree`; structured orth/pos/quote. Trade-off: full TEI is ~32 MiB uncompressed; tests use a tiny TEI fixture archive.
- **Decision 2: Pilot pairs TSV (Tatoeba column schema), not weekly dump parse** — avoids huge downloads; same schema for a later derive. Trade-off: default example coverage is seed-sized; README/manifest/`pairs_source` must say so.
- **Decision 3: POS alias map + lemma fallback** — FreeDict `n`/`v` vs spine `noun`/`verb`. Unknown spine POS and POS miss both use `lemma_fallback`.
- **Decision 4: Layered `gloss.csv` + `examples.csv`** — license separability; examples optional. Trade-off: Phase 3 must join layers.
- **Decision 5: Duplicate thin cache/fetch helpers in enrichment** — do not extract a shared HTTP kit in this change (YAGNI / surgical). Trade-off: intentional duplication with spine gates.
- **Decision 6: Stdlib only** — no lxml, no pandas, no httpx.
- **Decision 7: First gloss quote / first example row** — deterministic; sense QA out of scope.
- **Decision 8: Repo-root `NOTICE` + copy into enrichment output** — product co-ship posture for enriched datasets without `.apkg` yet.
- **Decision 9: cwd-relative defaults** — `data/spine/spine.csv`, `data/cache/enrichment/`, `data/enrich/`.
- **Decision 10: Nested `enrich build`** — mirrors `spine build`.
- **Decision 11: Sequential temp+replace like spine** — crash between replaces may mismatch until next success (spec aligned).
- **Decision 12: `pins=` override is test-only** — production CLI never passes custom pins; tests may inject fixture Pins.

---

## Detailed Implementation Plan

<!-- CRITICAL: Semantic split boundary line. Content below this header is DetailedRange. -->
<!-- ZERO-DECISION RULE: Leave zero choices open to the implementer. -->

### 4. Target Scope & File Boundary Allowlist

- **New Files to Create:**
  - `src/anki_decks/enrichment/__init__.py` — export `build_enrichment`, `EnrichmentError`, `EnrichBuildResult`, `Pin`.
  - `src/anki_decks/enrichment/pins.json` — exact pin objects from Step 0/1.
  - `src/anki_decks/enrichment/model.py` — constants, `Pin`, row/result dataclasses, errors.
  - `src/anki_decks/enrichment/ingest.py` — load pins, ensure cache, parse FreeDict, load pairs, join, write artifacts, `build_enrichment`.
  - `src/anki_decks/enrichment/data/tatoeba-en-ru-pairs.tsv` — exact bundled seed from Step 0.
  - `NOTICE` — root draft from Step 3 (exact text below).
  - `tests/fixtures/enrichment/spine_sample.csv` — input spine slice.
  - `tests/fixtures/enrichment/freedict_sample.tei` — exact TEI bytes from Step 2.
  - `tests/fixtures/enrichment/expected_gloss.csv` — golden gloss output.
  - `tests/fixtures/enrichment/expected_examples.csv` — golden examples output.
  - `tests/test_enrichment_join.py` — gloss/example join unit tests (pairs from package resource).
  - `tests/test_enrichment_cache.py` — checksum, offline miss, allowlist, redirect, oversize; builds fixture `.tar.xz` in-process from `freedict_sample.tei` (do not commit binary archives).
  - `tests/test_enrichment_build.py` — e2e `build_enrichment` + CLI wiring + prior-artifact + manifest counters.
- **Existing Files to Modify:**
  - `src/anki_decks/cli.py` — add `enrich` → `build` with flags; dispatch; keep bare `main([]) == 0`.
  - `tests/test_cli.py` — help mentions `enrich`; `main(["enrich"])` without subcommand is non-zero (argparse `required=True`).
  - `.gitignore` — **append** `data/enrich/` if absent (keep `data/cache/`).
  - `README.md` — add enrich build notes under existing `## CLI` (exact bullets in Step 3).
  - `pyproject.toml` — hatch force-include for `pins.json` and `data/tatoeba-en-ru-pairs.tsv`.
- **Explicitly Prohibited Files:**
  - `openspec/config.yaml`; living `openspec/specs/**` (archive-time only).
  - `src/anki_decks/spine/**` production logic (do not refactor shared fetch).
  - Packer/note-model modules; kaikki forms pipeline; LexiCore; EFLLex.
  - Runtime dependency additions beyond existing tool deps.
  - Duplicate fixture TSV under `tests/fixtures/enrichment/` for pairs (use package resource).
  - `.env`, `.env.example`.

### 5. Step-by-Step Execution Logic

#### Step 0: Pin digests and bundled pairs (locked)

FreeDict pin (bytes fetched 2026-12-09):

- URL: `https://download.freedict.org/dictionaries/eng-rus/2026.12.07/freedict-eng-rus-2026.12.07.src.tar.xz`
- filename: `freedict-eng-rus-2026.12.07.src.tar.xz`
- sha256: `6cabf613395053f8031faaf0710beca5b295ec890388394bea7a0f34c2e7b7f9`
- license: `CC BY-SA 3.0`
- attribution: `FreeDict eng-rus 2026.12.07 (WikDict/Wiktionary-derived); https://freedict.org/`

Bundled pairs seed — exact file bytes (UTF-8, tab-separated, trailing newline) at `src/anki_decks/enrichment/data/tatoeba-en-ru-pairs.tsv`:

```tsv
en_id	ru_id	en_text	ru_text	en_username	ru_username
1	2	Hello, world!	Привет, мир!	alice	bob
3	4	They abandon the plan.	Они оставляют план.	carol	dave
5	6	Cast the line carefully.	Забрось леску аккуратно.	eve	frank
7	8	The ship dropped anchor.	Корабль бросил якорь.	grace	heidi
9	10	Short.	Коротко.	ian	jane
11	12	This sentence is deliberately made longer than one hundred twenty characters so that the enrichment length filter rejects it as an example candidate for hello.	Это слишком длинно.	kim	lee
```

- sha256: `0b8f12b1cead4d51f2362e69f5af921b83dbed902d5a3c6aa5abd86c919740f2`
- pin id: `tatoeba_pairs`
- filename: `tatoeba-en-ru-pairs.tsv`
- url: `""` (empty — bundled; no download)
- license: `pilot schema seed (not a Tatoeba dump); columns mirror Tatoeba exports for Phase 6`
- attribution: `Project-bundled EN-RU pairs pilot seed for offline fixture-N enrichment; replace with attributed Tatoeba exports before redistributing example text`

Apply MUST write these exact digests into `pins.json`. Do not invent new FreeDict digests unless intentionally bumping the FreeDict version in a superseding change.

#### Step 1: Data models & pins

`model.py` defines constants from Protocol plus:

```python
@dataclass(frozen=True, slots=True)
class Pin:
    id: str
    filename: str
    url: str
    sha256: str
    license: str
    attribution: str


@dataclass(frozen=True, slots=True)
class GlossRow:
    lemma: str
    pos: str
    gloss_ru: str
    match_kind: str  # "pos" | "lemma_fallback"


@dataclass(frozen=True, slots=True)
class ExampleRow:
    lemma: str
    pos: str
    en_text: str
    ru_text: str
    en_id: str
    ru_id: str
    en_username: str
    ru_username: str


@dataclass(frozen=True, slots=True)
class EnrichBuildResult:
    spine_row_count: int
    gloss_row_count: int
    gloss_match_pos: int
    gloss_match_lemma_fallback: int
    example_row_count: int
    output_dir: Path


class EnrichmentError(Exception): ...
class ChecksumError(EnrichmentError): ...
class MissingSourceError(EnrichmentError): ...
class FetchError(EnrichmentError): ...
class SchemaError(EnrichmentError): ...
```

`pins.json` exact content:

```json
{
  "pins": [
    {
      "id": "freedict",
      "filename": "freedict-eng-rus-2026.12.07.src.tar.xz",
      "url": "https://download.freedict.org/dictionaries/eng-rus/2026.12.07/freedict-eng-rus-2026.12.07.src.tar.xz",
      "sha256": "6cabf613395053f8031faaf0710beca5b295ec890388394bea7a0f34c2e7b7f9",
      "license": "CC BY-SA 3.0",
      "attribution": "FreeDict eng-rus 2026.12.07 (WikDict/Wiktionary-derived); https://freedict.org/"
    },
    {
      "id": "tatoeba_pairs",
      "filename": "tatoeba-en-ru-pairs.tsv",
      "url": "",
      "sha256": "0b8f12b1cead4d51f2362e69f5af921b83dbed902d5a3c6aa5abd86c919740f2",
      "license": "pilot schema seed (not a Tatoeba dump); columns mirror Tatoeba exports for Phase 6",
      "attribution": "Project-bundled EN-RU pairs pilot seed for offline fixture-N enrichment; replace with attributed Tatoeba exports before redistributing example text"
    }
  ]
}
```

Hatch force-include — **merge** into the existing `[tool.hatch.build.targets.wheel.force-include]` table (keep the current spine pins entry; **append** these two keys):

```toml
"src/anki_decks/enrichment/pins.json" = "anki_decks/enrichment/pins.json"
"src/anki_decks/enrichment/data/tatoeba-en-ru-pairs.tsv" = "anki_decks/enrichment/data/tatoeba-en-ru-pairs.tsv"
```

#### Step 2: Ingest helpers + unit tests

All runtime logic in `ingest.py` (types/constants in `model.py`):

- `load_pins() -> list[Pin]` via `importlib.resources.files("anki_decks.enrichment").joinpath("pins.json")`.
- `_bundled_pairs_bytes() -> bytes` via `importlib.resources.files("anki_decks.enrichment").joinpath("data/tatoeba-en-ru-pairs.tsv").read_bytes()` (no `data` package `__init__.py` required when using `joinpath`).
- `_cache_target(pin, cache_dir)` — basename safety as spine → else `SchemaError(f"unsafe pin filename: {pin.filename}")`.
- `_sha256_file(path)` / `_sha256_bytes(data)` — hex digest.
- `ensure_cached(pin, cache_dir, *, offline) -> Path`:
  1. `cache_dir.mkdir(parents=True, exist_ok=True)`; `target = _cache_target(...)`.
  2. If target exists and hash matches → return target.
  3. If `pin.id == "tatoeba_pairs"`: write `_bundled_pairs_bytes()` to `{target.name}.tmp` under `cache_dir`; on any failure unlink tmp; verify sha256 against `pin.sha256` else `ChecksumError`; `os.replace`; return target. Never download. `offline` ignored for this pin.
  4. If target exists, hash mismatches, offline → `ChecksumError`.
  5. If missing and offline → `MissingSourceError`.
  6. Else download FreeDict: if `not pin.url` → `FetchError` reason `empty download url`; else `_download`; write temp; on failure unlink temp; verify; replace.
- `_download(pin) -> bytes` — parse URL; require `https` and host in `ALLOWED_HOSTS` else reason `url not allowlisted`; no-redirect opener raising `FetchError` reason `redirect not allowed`; timeout 60; chunks 65536; oversize → `response exceeds 33554432 bytes`.
- `load_spine(path: Path) -> list[tuple[str,str,str,str]]`:
  - If `not path.is_file()` → `SchemaError(f"spine file not found: {path}")`.
  - DictReader UTF-8; `missing = [c for c in SPINE_REQUIRED_COLUMNS if c not in (reader.fieldnames or [])]`; if missing → `SchemaError(f"spine missing required column(s): {', '.join(missing)}")`.
  - For each row: strip `lemma,pos,cefr,provenance`; skip if lemma or pos empty; append `(lemma.lower(), pos, cefr, provenance)` (lemma via `str.lower`, matching spine ingest; others stripped as-is). Keep duplicate identities if present (no dedupe).
- `load_freedict_gloss_index(archive_path: Path) -> dict[str, list[tuple[str, str]]]`:
  - `tarfile.open(archive_path, mode="r:xz")`.
  - Find member name ending with `/eng-rus.tei` or equal `eng-rus.tei`; else `SchemaError("freedict archive missing eng-rus.tei")`.
  - `ET.iterparse(member_file, events=("end",))` with defused parsing: do **not** resolve DTD/external entities (use default ElementTree without custom entity expansion; fixture TEI has no DOCTYPE).
  - On end event where `elem.tag == "{http://www.tei-c.org/ns/1.0}entry"` or `elem.tag == "entry"`:
    - `orth_el = elem.find("tei:form/tei:orth", TEI_NS) or elem.find("form/orth")`; `orth = (orth_el.text or "").strip()` if orth_el is not None else `""`.
    - `pos_el = elem.find("tei:gramGrp/tei:pos", TEI_NS) or elem.find("gramGrp/pos")`; `pos = (pos_el.text or "").strip()` if pos_el is not None else `""`.
    - Collect quotes: for each `cit` in `elem.findall(".//tei:cit", TEI_NS) + elem.findall(".//cit")` where `cit.get("type") == "trans"` and (`cit.get("{http://www.w3.org/XML/1998/namespace}lang") == "ru"` or `cit.get("lang") == "ru"`): append stripped text of each child `quote` / `{ns}quote` if non-empty.
    - If `orth` and quotes non-empty: `index.setdefault(orth.lower(), []).append((pos.lower(), quotes[0]))`.
    - Increment entry counter; if counter > `MAX_TEI_ENTRIES` → `SchemaError(f"freedict tei exceeds max entries: {MAX_TEI_ENTRIES}")`.
    - `elem.clear()`.
  - Return index.
- `load_tatoeba_pairs(path: Path) -> list[dict[str,str]]` — DictReader `delimiter="\t"`; missing columns → `SchemaError(f"tatoeba pairs missing required column(s): {', '.join(missing)}")`; return list of `{k: (row.get(k) or "").strip() for k in PAIRS_REQUIRED_COLUMNS}` in file order.
- `map_spine_pos(pos: str) -> str | None` — `POS_ALIASES.get(pos.lower())`.
- `select_gloss` **exact**:

```python
def select_gloss(
    index: dict[str, list[tuple[str, str]]],
    lemma: str,
    spine_pos: str,
) -> tuple[str, str] | None:
    entries = index.get(lemma, [])
    if not entries:
        return None
    aliased = map_spine_pos(spine_pos)
    if aliased is not None:
        for fd_pos, gloss in entries:
            if fd_pos == aliased:
                return gloss, "pos"
    return entries[0][1], "lemma_fallback"
```

- `_lemma_token_in_en(lemma: str, en_text: str) -> bool` — `re.search(rf"(?<!\w){re.escape(lemma.lower())}(?!\w)", en_text.lower(), flags=re.UNICODE) is not None`.
- `select_example(pairs, lemma: str) -> dict[str,str] | None` — iterate pairs in order; skip if `en` or `ru` empty; skip if `not (EXAMPLE_EN_MIN_LEN <= len(en) <= EXAMPLE_EN_MAX_LEN)` where `len` is Python Unicode code-point length; skip if not `_lemma_token_in_en`; else return that row.
- `join_enrichment(spine_rows, gloss_index, pairs) -> tuple[list[GlossRow], list[ExampleRow], int, int]`:
  - `gloss_match_pos = 0`; `gloss_match_lemma_fallback = 0`; lists empty.
  - For each `(lemma, pos, _, _)` in spine order: `hit = select_gloss(gloss_index, lemma, pos)`; if None continue; `gloss, kind = hit`; append `GlossRow(lemma, pos, gloss, kind)`; if kind == `"pos"`: `gloss_match_pos += 1` else `gloss_match_lemma_fallback += 1`; `ex = select_example(pairs, lemma)`; if ex: append `ExampleRow(lemma=lemma, pos=pos, en_text=ex["en_text"], ru_text=ex["ru_text"], en_id=ex["en_id"], ru_id=ex["ru_id"], en_username=ex["en_username"], ru_username=ex["ru_username"])`.
  - Return gloss_rows, example_rows, gloss_match_pos, gloss_match_lemma_fallback.
- `write_artifacts(*, gloss_rows, example_rows, pins, output_dir, spine_path, spine_row_count, gloss_match_pos, gloss_match_lemma_fallback) -> None`:
  - Temps: `gloss.csv.tmp`, `examples.csv.tmp`, `manifest.json.tmp`, `NOTICE.tmp` under `output_dir`.
  - Write gloss CSV with `csv.writer(..., lineterminator="\n")`, header, rows in list order, file ends with `\n`.
  - Write examples CSV same way.
  - Manifest dict exactly keys from Protocol (`spine_basename=Path(spine_path).name`, `pairs_source=PAIRS_SOURCE`, counters from args/`len`); `json.dump(..., indent=2, sort_keys=True)` + trailing `\n`.
  - Write `NOTICE_TEXT` (from `model.py`, exact Step 3 string) as UTF-8 to `NOTICE.tmp`.
  - `os.replace` in order: gloss → examples → manifest → NOTICE.
- `build_enrichment(...)`:
  1. `pin_list = list(pins) if pins is not None else load_pins()`.
  2. If `len(pin_list) != 2` or `{p.id for p in pin_list} != {"freedict", "tatoeba_pairs"}` → `SchemaError("pins must include freedict and tatoeba_pairs")`.
  3. `by_id = {p.id: p for p in pin_list}`.
  4. `freedict_path = ensure_cached(by_id["freedict"], cache_dir, offline=offline)`.
  5. `pairs_path = ensure_cached(by_id["tatoeba_pairs"], cache_dir, offline=offline)`.
  6. `spine_rows = load_spine(spine_path)`.
  7. `gloss_index = load_freedict_gloss_index(freedict_path)`.
  8. `pairs = load_tatoeba_pairs(pairs_path)`.
  9. `gloss_rows, example_rows, g_pos, g_fb = join_enrichment(spine_rows, gloss_index, pairs)`.
  10. `output_dir.mkdir(parents=True, exist_ok=True)`.
  11. `write_artifacts(gloss_rows=gloss_rows, example_rows=example_rows, pins=pin_list, output_dir=output_dir, spine_path=spine_path, spine_row_count=len(spine_rows), gloss_match_pos=g_pos, gloss_match_lemma_fallback=g_fb)`.
  12. Return `EnrichBuildResult(spine_row_count=len(spine_rows), gloss_row_count=len(gloss_rows), gloss_match_pos=g_pos, gloss_match_lemma_fallback=g_fb, example_row_count=len(example_rows), output_dir=output_dir)`.

Exact fixtures:

`tests/fixtures/enrichment/spine_sample.csv`:

```csv
lemma,pos,cefr,provenance
hello,noun,A1,cefrj
abandon,verb,B1,cefrj
cast,verb,C1,octanove
anchor,noun,B2,cefrj
zeitgeist,noun,C2,octanove
```

`tests/fixtures/enrichment/freedict_sample.tei` exact bytes (UTF-8, trailing newline):

```xml
<?xml version="1.0" encoding="UTF-8"?>
<TEI xmlns="http://www.tei-c.org/ns/1.0">
  <text><body>
    <entry><form><orth>hello</orth></form><gramGrp><pos>interjection</pos></gramGrp><sense><cit type="trans" xml:lang="ru"><quote>привет</quote></cit></sense></entry>
    <entry><form><orth>abandon</orth></form><gramGrp><pos>n</pos></gramGrp><sense><cit type="trans" xml:lang="ru"><quote>бесшабашность</quote></cit></sense></entry>
    <entry><form><orth>abandon</orth></form><gramGrp><pos>v</pos></gramGrp><sense><cit type="trans" xml:lang="ru"><quote>покидать</quote></cit></sense></entry>
    <entry><form><orth>cast</orth></form><gramGrp><pos>n</pos></gramGrp><sense><cit type="trans" xml:lang="ru"><quote>бросок</quote></cit></sense></entry>
    <entry><form><orth>cast</orth></form><gramGrp><pos>v</pos></gramGrp><sense><cit type="trans" xml:lang="ru"><quote>бросать</quote></cit></sense></entry>
    <entry><form><orth>anchor</orth></form><gramGrp><pos>n</pos></gramGrp><sense><cit type="trans" xml:lang="ru"><quote>якорь</quote></cit></sense></entry>
  </body></text>
</TEI>
```

Test setup builds xz tar with member `eng-rus/eng-rus.tei` = those bytes; fixture Pins use sha256 of that archive and of bundled pairs bytes from `_bundled_pairs_bytes()`.

`expected_gloss.csv`:

```csv
lemma,pos,gloss_ru,match_kind
hello,noun,привет,lemma_fallback
abandon,verb,покидать,pos
cast,verb,бросать,pos
anchor,noun,якорь,pos
```

`expected_examples.csv`:

```csv
lemma,pos,en_text,ru_text,en_id,ru_id,en_username,ru_username
hello,noun,"Hello, world!","Привет, мир!",1,2,alice,bob
abandon,verb,They abandon the plan.,Они оставляют план.,3,4,carol,dave
cast,verb,Cast the line carefully.,Забрось леску аккуратно.,5,6,eve,frank
anchor,noun,The ship dropped anchor.,Корабль бросил якорь.,7,8,grace,heidi
```

Include tests: golden join vs expected CSVs; unknown spine POS (`select_gloss` with pos `foobar` on `abandon` → `lemma_fallback` first entry); missing gloss drops `zeitgeist`; example optional; checksum offline miss FreeDict; unsafe filename; non-allowlisted URL; empty url → FetchError `empty download url`; spine missing file; spine missing column; prior artifacts left when join fails before replace (seed output then fail with bad pins mid-build via monkeypatch); e2e manifest asserts `pairs_source`, counters `gloss_match_pos==3`, `gloss_match_lemma_fallback==1`, `example_row_count==4`, `spine_row_count==5`, `spine_basename` equals sample filename.

Verify Step 2: `uv run ruff check src tests && uv run ruff format --check src tests && uv run ty check && uv run pytest tests/test_enrichment_join.py tests/test_enrichment_cache.py -q`.

#### Step 3: CLI wiring + NOTICE + docs

- `NOTICE_TEXT` constant in `model.py` is exactly the following string (UTF-8, including a trailing newline after the last line). Apply also creates repo-root `NOTICE` with identical bytes (docs deliverable; runtime enrich embeds the same constant into `output_dir/NOTICE` via `write_artifacts`).

```text
NOTICE

Non-commercial redistribution intent (v1)
-----------------------------------------
This project's redistributable vocabulary/enrichment outputs are intended for
non-commercial use in v1.

Spine layer (separable)
-----------------------
CEFR-J Vocabulary Profile — cite TUFS / CEFR-J as required by upstream terms.
Octanove Vocabulary Profile C1/C2 — CC BY-SA 4.0.

Enrichment layer (separable)
----------------------------
FreeDict eng-rus — CC BY-SA 3.0 (WikDict/Wiktionary-derived); attribution required;
ShareAlike obligations may apply to adapted enrichment gloss data.
Example pairs in this change are a project pilot schema seed (Tatoeba export
column layout), not a redistributed Tatoeba dump. Replace with attributed
Tatoeba exports before redistributing example text (CC BY 2.0 FR).

Do not redistribute Oxford wordlists or LexiDeck paid content as project data.
```

- Apply writes repo-root `NOTICE` with identical `NOTICE_TEXT` bytes.
- `write_artifacts` writes `output_dir/NOTICE` with identical `NOTICE_TEXT` bytes.
- `cli.py`:
  - Add `enrich` → `build` with `--spine` default `Path("data/spine/spine.csv")`, `--cache-dir` default `Path("data/cache/enrichment")`, `--output-dir` default `Path("data/enrich")`, `--offline` store_true.
  - Dispatch to `build_enrichment(...)`; `EnrichmentError` → stderr `error: {exc}` return `1`.
  - Keep bare invocation `0`; spine unchanged.
- `tests/test_cli.py`: help lists `enrich`; `main(["enrich", "--help"])` ok; `main(["enrich"])` non-zero.
- `tests/test_enrichment_build.py`: API e2e offline with fixture pins; CLI success monkeypatch `load_pins` only; CLI fail offline empty FreeDict cache with stderr startswith `error:`; assert output `NOTICE` equals `NOTICE_TEXT`.
- `.gitignore`: append `data/enrich/` if missing.
- README under `## CLI` add exactly these lines after spine notes:

```markdown
- `uv run anki-decks enrich build` — join FreeDict glosses + pilot EN–RU example pairs onto `data/spine/spine.csv` → `data/enrich/`
- Flags: `--spine`, `--cache-dir` (default `data/cache/enrichment`), `--output-dir` (default `data/enrich`), `--offline`
- FreeDict may download into the cache when not `--offline`; example pairs come from the package pilot seed (`pairs_source=pilot_schema_seed`), not a full Tatoeba dump
```

- Verify §6.

### 6. Verification Commands & Regression Tests

```bash
uv run ruff check src tests
uv run ruff format --check src tests
uv run ty check
uv run pytest
```

Optional operator smoke (network allowed for FreeDict, not required for apply done):

```bash
uv run anki-decks spine build --offline
uv run anki-decks enrich build
test -f data/enrich/gloss.csv && test -f data/enrich/examples.csv && test -f data/enrich/manifest.json
test -f data/enrich/NOTICE && test -f NOTICE
```
