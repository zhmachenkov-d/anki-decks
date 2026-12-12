# Technical Design: Add Tatoeba dump enrichment

- **Status:** In Review
- **Target Release:** post–Phase 6 enrichment quality

---

## Part 1: Feature Architecture (FeatureRange)

### 1. Heilmeier Catechism & Problem Context

1. **What are we trying to do?** Replace pilot EN–RU example pairs with attributed pairs derived from pinned Tatoeba weekly dumps.
2. **How is it done today?** Bundled `tatoeba-en-ru-pairs.tsv` copied into cache; `pairs_source=pilot_schema_seed`; no dump download.
3. **What is new?** Pins for `sentences_detailed.tar.bz2` + `links.tar.bz2` on `downloads.tatoeba.org`; derive eng–rus pairs with usernames; raise download size limit; fixture shards for CI.
4. **Who cares?** Redistributors can ship example text under CC BY 2.0 FR with author attribution.
5. **Risks?** Weekly dump rotation (lock sha256). Large downloads (512 MiB ceiling). Full-corpus RAM for eng/rus index (accept for v1; fixture-N in CI). Tar member must be exact basename `sentences_detailed.csv` / `links.csv`. Download timeout 600s for large dumps.
6. **Cost?** No new deps; operator bandwidth/CPU; CI fixture-only.
7. **Timeline?** One PR after review.
8. **Exams?** Offline missing dump → fail; fixture derive → golden examples; manifest `pairs_source=tatoeba_exports`; no pilot path/bundle; NOTICE/README updated; ruff/ty/pytest green without live Tatoeba.

### 2. System Architecture & Component Interaction

```text
  enrich build
       │
       ├─ ensure_cached(freedict)           # unchanged allowlist host
       ├─ ensure_cached(sentences_detailed) # downloads.tatoeba.org
       ├─ ensure_cached(links)
       ├─ derive_en_ru_pairs(sentences, links) → list[dict]
       └─ join_enrichment(..., pairs)       # existing select_example filters
```

### 3. Decisions & Trade-offs Weighed

1. Official dumps (operator): `sentences_detailed` + `links` (need usernames).
2. Three pins; remove pilot TSV + hatch entry + bundle special-case.
3. `PAIRS_SOURCE = "tatoeba_exports"`.
4. `ALLOWED_HOSTS |= {downloads.tatoeba.org}`; `MAX_DOWNLOAD_BYTES = 512 MiB`.
5. Derive every enrich from cached dumps (no derived-pairs cache file in v1).
6. Apply Step 0 locks live sha256 into `pins.json` (weekly URLs, frozen digest).

---

## Detailed Implementation Plan

### 4. Target Scope & File Boundary Allowlist

- **Modify:** `src/anki_decks/enrichment/pins.json`; `model.py`; `ingest.py`; `NOTICE`; `README.md`; `pyproject.toml` (remove pairs force-include); `tests/test_enrichment_*.py`; `tests/test_pipeline_build.py`
- **New:** `tests/fixtures/enrichment/tatoeba/sentences_detailed.csv` and `links.csv` (exact contents in Step 6); tests build `.tar.bz2` in-process via `tarfile` (no prebuilt archives in git)
- **Delete:** `src/anki_decks/enrichment/data/tatoeba-en-ru-pairs.tsv` (remove empty `data/` package dir if unused)
- **Prohibited:** spine/notes/pack/qa/pipeline behavior changes beyond enrichment pin helpers in pipeline tests; forms/LexiCore; CI workflows; new third-party deps; living `openspec/specs/**` (archive sync later)

### 5. Step-by-Step Execution Logic

#### Step 0: Lock dump digests (apply-time)

```bash
# From repo root; records sha256 of current weekly exports into pins.json
uv run python - <<'PY'
import hashlib, urllib.request
from pathlib import Path
urls = {
  "tatoeba_sentences_detailed": "https://downloads.tatoeba.org/exports/sentences_detailed.tar.bz2",
  "tatoeba_links": "https://downloads.tatoeba.org/exports/links.tar.bz2",
}
cache = Path("data/cache/enrichment"); cache.mkdir(parents=True, exist_ok=True)
for pid, url in urls.items():
    dest = cache / url.rsplit("/", 1)[-1]
    if not dest.is_file():
        urllib.request.urlretrieve(url, dest)
    digest = hashlib.sha256(dest.read_bytes()).hexdigest()
    print(pid, dest.name, digest, dest.stat().st_size)
PY
```

Write those digests into `pins.json` before finishing implementation. If download fails in the environment, stop and report—do not invent digests.

#### Step 1: Constants (`model.py`)

```python
ALLOWED_HOSTS = frozenset({"download.freedict.org", "downloads.tatoeba.org"})
MAX_DOWNLOAD_BYTES = 512 * 1024 * 1024
PAIRS_SOURCE = "tatoeba_exports"
TATOEBA_SENTENCE_COLUMNS = (
    "id", "lang", "text", "username", "date_added", "date_last_modified"
)  # documentation only; parser uses index positions 0..3
```

Edit **only** the enrichment-layer example sentences paragraph inside `NOTICE_TEXT` and repo-root `NOTICE` (keep NC intent, spine, FreeDict, Oxford/LexiDeck lines unchanged). New paragraph body:

```text
Example sentences come from pinned Tatoeba weekly exports
(sentences_detailed + links) under CC BY 2.0 FR; attribute Tatoeba and the
per-sentence author usernames carried on example rows. Do not omit attribution
when redistributing example text.
```

After edit, `NOTICE_TEXT` and repo-root `NOTICE` MUST be identical byte-for-byte.

#### Step 2: `pins.json`

Exact shape (sha256 from Step 0):

Keep the existing FreeDict pin object byte-identical to today’s `pins.json` entry (`id`, `filename`, `url`, `sha256`, `license`, `attribution`). Replace only the `tatoeba_pairs` pin with the two dump pins below (`sha256` from Step 0):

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
      "id": "tatoeba_sentences_detailed",
      "filename": "sentences_detailed.tar.bz2",
      "url": "https://downloads.tatoeba.org/exports/sentences_detailed.tar.bz2",
      "sha256": "<STEP0>",
      "license": "CC BY 2.0 FR",
      "attribution": "Tatoeba Project weekly export sentences_detailed; attribute Tatoeba and sentence authors"
    },
    {
      "id": "tatoeba_links",
      "filename": "links.tar.bz2",
      "url": "https://downloads.tatoeba.org/exports/links.tar.bz2",
      "sha256": "<STEP0>",
      "license": "CC BY 2.0 FR",
      "attribution": "Tatoeba Project weekly export links"
    }
  ]
}
```

#### Step 3: Cache / download (`ingest.py`)

1. Delete the `if pin.id == "tatoeba_pairs":` bundle branch entirely.
2. All pins with URLs use `_download` + allowlist (`ALLOWED_HOSTS` adds `downloads.tatoeba.org`).
3. Replace the `build_enrichment` pin guard wholesale with:
   ```python
   required = {"freedict", "tatoeba_sentences_detailed", "tatoeba_links"}
   if len(pin_list) != 3 or {p.id for p in pin_list} != required:
       raise SchemaError(
           "pins must include freedict, tatoeba_sentences_detailed, and tatoeba_links"
       )
   ```
   (tests match prefix `pins must include`). Do not leave `len(pin_list) != 2` or the old id set.
4. Set `MAX_DOWNLOAD_BYTES = 512 * 1024 * 1024` in `model.py` (shared for all pins).
5. In `_download`, set `timeout=600` for every pin download (FreeDict and Tatoeba; was 60). No host-specific timeout or size branching.
6. Fake openers in cache tests: change every `def open(self, request, timeout=60)` signature to `def open(self, request, timeout=600)` (exact default 600; no `timeout=...` wildcard).

#### Step 4: Derive pairs (`ingest.py`)

Add these helpers in `src/anki_decks/enrichment/ingest.py` (same module as FreeDict/load_pins) with locked contracts:

```python
def _open_tar_member_text(archive: Path, exact_member_name: str) -> io.TextIOWrapper:
    # tarfile.open(archive, mode="r:bz2")
    # Scan members; keep those whose Path(name).name == exact_member_name.
    # 0 matches → raise SchemaError(f"archive missing {exact_member_name}")
    # >1 matches → raise SchemaError(f"archive has duplicate {exact_member_name}")
    # Open the single match as text: encoding="utf-8", errors="strict", newline="".
```

```python
def load_tatoeba_sentences(archive: Path) -> dict[str, tuple[str, str, str]]:
    # Member basename: sentences_detailed.csv (via _open_tar_member_text).
    # Read TSV with csv.reader(delimiter="\\t").
    # Keep row only when:
    #   len(fields) >= 4
    #   and fields[0].strip() and fields[1].strip() in {"eng", "rus"}
    #   and fields[2].strip()  # non-empty text
    # Dict key = fields[0].strip(); value = (
    #   fields[1].strip(), fields[2].strip(), fields[3].strip()
    # ). Username may be empty string.
    # Extra columns (date_*) ignored. Duplicate ids: last row wins.
    # Malformed / non-eng/rus rows: skip (do not raise).
```

```python
def load_tatoeba_links(archive: Path) -> list[tuple[str, str]]:
    # Member basename: links.csv.
    # Read TSV with csv.reader(delimiter="\\t").
    # Keep row only when len(fields) >= 2 and both fields[0].strip() and
    # fields[1].strip() are non-empty; append (id, translation_id) stripped.
    # Malformed rows: skip (do not raise). Order = file order.
```

```python
def derive_en_ru_pairs(
    sentences: dict[str, tuple[str, str, str]],
    links: list[tuple[str, str]],
) -> list[dict[str, str]]:
    out: list[dict[str, str]] = []
    seen: set[frozenset[str]] = set()
    for left_id, right_id in links:
        left = sentences.get(left_id)
        right = sentences.get(right_id)
        if left is None or right is None:
            continue
        left_lang, left_text, left_user = left
        right_lang, right_text, right_user = right
        if {left_lang, right_lang} != {"eng", "rus"}:
            continue
        if left_lang == "eng":
            en_id, ru_id = left_id, right_id
            en_text, ru_text = left_text, right_text
            en_user, ru_user = left_user, right_user
        else:
            en_id, ru_id = right_id, left_id
            en_text, ru_text = right_text, left_text
            en_user, ru_user = right_user, left_user
        if not en_text or not ru_text:
            continue
        if not (en_id.isdigit() and ru_id.isdigit()):
            continue
        key = frozenset({en_id, ru_id})
        if key in seen:
            continue
        seen.add(key)
        out.append(
            {
                "en_id": en_id,
                "ru_id": ru_id,
                "en_text": en_text,
                "ru_text": ru_text,
                "en_username": en_user,
                "ru_username": ru_user,
            }
        )
    out.sort(key=lambda r: (int(r["en_id"]), int(r["ru_id"])))
    return out
```

After the pin guard, `build_enrichment` body MUST be exactly:

```python
by_id = {p.id: p for p in pin_list}
freedict_path = ensure_cached(by_id["freedict"], cache_dir, offline=offline)
sentences_path = ensure_cached(
    by_id["tatoeba_sentences_detailed"], cache_dir, offline=offline
)
links_path = ensure_cached(by_id["tatoeba_links"], cache_dir, offline=offline)
spine_rows = load_spine(spine_path)
gloss_index = load_freedict_gloss_index(freedict_path)
pairs = derive_en_ru_pairs(
    load_tatoeba_sentences(sentences_path),
    load_tatoeba_links(links_path),
)
gloss_rows, example_rows, g_pos, g_fb = join_enrichment(
    spine_rows, gloss_index, pairs
)
output_dir.mkdir(parents=True, exist_ok=True)
write_artifacts(
    gloss_rows=gloss_rows,
    example_rows=example_rows,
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
    output_dir=output_dir,
)
```

Delete `load_tatoeba_pairs` and `_bundled_pairs_bytes` (dump derive is the only pairs path). Keep `select_example` / `join_enrichment` signatures unchanged (pairs still `list[dict[str, str]]` with the same keys). Loaders run before `write_artifacts`, so `SchemaError` from missing/duplicate members fails the build with prior artifacts unchanged (covered by loader unit tests + existing pre-replace SchemaError test; no separate e2e for bad archives).

#### Step 5: Remove pilot package data

- Delete `src/anki_decks/enrichment/data/tatoeba-en-ru-pairs.tsv` and `_bundled_pairs_bytes` / `load_tatoeba_pairs`
- Remove hatch force-include line for that TSV from `pyproject.toml`

#### Step 6: Fixtures & tests

Create under `tests/fixtures/enrichment/tatoeba/` the exact TSVs below (tab-separated; no header on links).

`sentences_detailed.csv` (must reproduce current golden `expected_examples.csv` plus length-filter cases):

```text
1	eng	Hello, world!	alice	2020-01-01 00:00:00	2020-01-01 00:00:00
2	rus	Привет, мир!	bob	2020-01-01 00:00:00	2020-01-01 00:00:00
3	eng	They abandon the plan.	carol	2020-01-01 00:00:00	2020-01-01 00:00:00
4	rus	Они оставляют план.	dave	2020-01-01 00:00:00	2020-01-01 00:00:00
5	eng	Cast the line carefully.	eve	2020-01-01 00:00:00	2020-01-01 00:00:00
6	rus	Забрось леску аккуратно.	frank	2020-01-01 00:00:00	2020-01-01 00:00:00
7	eng	The ship dropped anchor.	grace	2020-01-01 00:00:00	2020-01-01 00:00:00
8	rus	Корабль бросил якорь.	heidi	2020-01-01 00:00:00	2020-01-01 00:00:00
9	eng	Short.	ian	2020-01-01 00:00:00	2020-01-01 00:00:00
10	rus	Коротко.	jane	2020-01-01 00:00:00	2020-01-01 00:00:00
11	eng	This sentence is deliberately made longer than one hundred twenty characters so that the enrichment length filter rejects it as an example candidate for hello.	kim	2020-01-01 00:00:00	2020-01-01 00:00:00
12	rus	Это слишком длинно.	lee	2020-01-01 00:00:00	2020-01-01 00:00:00
```

`links.csv`:

```text
1	2
2	1
3	4
4	3
5	6
6	5
7	8
8	7
9	10
10	9
11	12
12	11
```

Add `tests/enrichment_tatoeba_fixtures.py` with:

```python
FIX = Path(__file__).parent / "fixtures" / "enrichment" / "tatoeba"

def make_tatoeba_archives(dest_dir: Path) -> tuple[Path, Path]:
    """Write sentences_detailed.tar.bz2 and links.tar.bz2 under dest_dir."""
```

Implementation: read fixture CSVs from `FIX`, write members with basename exactly `sentences_detailed.csv` / `links.csv` using `tarfile.open(..., mode="w:bz2")`. Return `(sentences_archive, links_archive)`.

In each consumer test module (`test_enrichment_cache.py`, `test_enrichment_join.py`, `test_enrichment_build.py`, `test_pipeline_build.py`) import exactly as:

```python
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from enrichment_tatoeba_fixtures import make_tatoeba_archives
```

Do not use `importlib` loaders or alternate module paths.

Update tests (exact contracts):

**`test_enrichment_cache.py`**

- Delete `test_bundled_pairs_cache_without_network`, `test_bundled_pairs_repairs_stale_cache`, and `_pairs_pin` / `_bundled_pairs_bytes` imports.
- Add `_tatoeba_sentences_pin(**overrides)` helper: id `tatoeba_sentences_detailed`, filename `sentences_detailed.tar.bz2`, url `https://downloads.tatoeba.org/exports/sentences_detailed.tar.bz2`, sha256 `"deadbeef"` unless overridden.
- Add `test_tatoeba_dump_offline_miss`: `ensure_cached(_tatoeba_sentences_pin(), tmp_path, offline=True)` raises `MissingSourceError` matching `missing cached source for pin tatoeba_sentences_detailed`.
- Add `test_tatoeba_dump_checksum_mismatch_offline`: write wrong bytes to `tmp_path / pin.filename`, call `ensure_cached(_tatoeba_sentences_pin(sha256="0" * 64), tmp_path, offline=True)`, expect `ChecksumError` matching `checksum mismatch for pin tatoeba_sentences_detailed` (mirrors FreeDict offline checksum test; shared `ensure_cached` path).
- Add exactly:
  ```python
  def test_tatoeba_allowlisted_host_reaches_download(
      tmp_path: Path, monkeypatch: pytest.MonkeyPatch
  ) -> None:
      pin = _tatoeba_sentences_pin(sha256=hashlib.sha256(b"ok").hexdigest())
      monkeypatch.setattr(ingest, "_download", lambda p: b"ok")
      target = ensure_cached(pin, tmp_path, offline=False)
      assert target.read_bytes() == b"ok"
  ```
  Keep `test_non_allowlisted_url` unchanged (example.com still FetchError).
- `test_oversize_rejection`: assert `FetchError` with `match=f"response exceeds {MAX_DOWNLOAD_BYTES} bytes"` (import `MAX_DOWNLOAD_BYTES`; after raise it equals `512 * 1024 * 1024`).
- FakeOpener signatures: change `timeout=60` defaults to `timeout=600` wherever they mirror `_download`.

**`test_enrichment_join.py`**

- Remove imports of `_bundled_pairs_bytes`, `load_tatoeba_pairs`; delete `pairs_path` fixture and `test_bundled_pairs_digest`.
- Add to the `anki_decks.enrichment.ingest` import list exactly:
  `derive_en_ru_pairs`, `load_tatoeba_sentences`, `load_tatoeba_links` (plus existing `join_enrichment`, `load_freedict_gloss_index`, `load_spine`, `select_example`, `select_gloss`).
- Add fixture `derived_pairs(tmp_path)`:
  ```python
  s_path, l_path = make_tatoeba_archives(tmp_path)
  return derive_en_ru_pairs(load_tatoeba_sentences(s_path), load_tatoeba_links(l_path))
  ```
- `test_golden_join` / `test_example_optional_and_length_reject`: take `derived_pairs` instead of `pairs_path`; pass that list to `join_enrichment` / `select_example`. Goldens (`expected_examples.csv`, `expected_gloss.csv`) unchanged.
- Add unit tests that call `_open_tar_member_text` only (shared helper for both dump loaders) on hand-built `.tar.bz2` archives:
  - `test_tatoeba_archive_missing_member`: archive with no member basename `sentences_detailed.csv` → `pytest.raises(SchemaError, match="archive missing sentences_detailed.csv")`.
  - `test_tatoeba_archive_duplicate_member`: archive with two members both basename `sentences_detailed.csv` → `pytest.raises(SchemaError, match="archive has duplicate sentences_detailed.csv")`.
  - Do not add separate missing/duplicate tests for `links.csv`; both loaders call the same helper with their exact member name.

**`test_enrichment_build.py`**

- Delete `_bundled_pairs_bytes` import.
- Replace `_fixture_pins(archive_bytes)` with `_fixture_pins(cache_dir: Path, freedict_bytes: bytes) -> list[Pin]`:
  1. `s_path, l_path = make_tatoeba_archives(cache_dir)` (writes `sentences_detailed.tar.bz2` and `links.tar.bz2` into `cache_dir`).
  2. Return three `Pin`s: freedict (`filename="freedict-sample.src.tar.xz"`, sha256 of `freedict_bytes`, `url=""`); `tatoeba_sentences_detailed` / `tatoeba_links` with filenames matching the archives, `url=""`, sha256 of each archive’s bytes, license/attribution `"test"`.
- `seeded_cache`: write FreeDict archive into `cache_dir` as today, then `pins = _fixture_pins(cache_dir, archive_bytes)` (archives already on disk under pin filenames).
- Manifest assert: `pairs_source == "tatoeba_exports"`.
- `test_load_pins_production_set`: expect `{p.id for p in pins} == {"freedict", "tatoeba_sentences_detailed", "tatoeba_links"}`.
- Pre-replace boom string may stay any `SchemaError("pins must include …")`; match remains `pins must include`.

**`test_pipeline_build.py`**

- Delete `_bundled_pairs_bytes` import.
- `_enrich_pins(cache_dir: Path, freedict_bytes: bytes) -> list[EnrichPin]`: same three-pin shape as `_fixture_pins`; call `make_tatoeba_archives(cache_dir)` so dump files land beside FreeDict under `data/cache/enrichment/`.
- `_warm_both`: after writing FreeDict archive into `tmp_path / "data" / "cache" / "enrichment" / "freedict-sample.src.tar.xz"`, call `_enrich_pins(enrich_cache_dir, archive_bytes)` so both `.tar.bz2` dumps are present with pin filenames before offline `build`.

#### Step 7: README

Apply these exact content replacements in `README.md` (preserve surrounding bullets/structure):

1. In the `build --offline` paragraph that currently says FreeDict under `data/cache/enrichment` and `tatoeba_pairs` may materialize from the package bundle: replace with warm FreeDict **and** Tatoeba `sentences_detailed.tar.bz2` + `links.tar.bz2` under `data/cache/enrichment/` (no package bundle fallback).
2. Enrich stage bullet currently “join FreeDict glosses + pilot EN–RU example pairs”: change to FreeDict glosses + EN–RU examples derived from pinned Tatoeba dumps.
3. Bullet that says example pairs come from the package pilot seed (`pairs_source=pilot_schema_seed`), not a full Tatoeba dump: replace with dumps downloaded/cached from `downloads.tatoeba.org` (`pairs_source=tatoeba_exports`); offline needs both dump archives in the enrichment cache.
4. Known limitations bullet about pilot schema seed / do not redistribute as Tatoeba: replace with examples are Tatoeba CC BY 2.0 FR with per-sentence author usernames on example rows; forms/gender still empty.

### 6. Verification Commands & Regression Tests

```bash
uv run ruff check src tests
uv run ruff format --check src tests
uv run ty check
uv run pytest
```
