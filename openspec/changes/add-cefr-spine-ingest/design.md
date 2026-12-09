# Technical Design: Add CEFR spine ingest

* **Status:** In Review
* **Target Release:** ROADMAP Phase 1

---

## Part 1: Feature Architecture (FeatureRange)

### 1. Heilmeier Catechism & Problem Context

1. **What are we trying to do?** Build a reproducible local table of English headwords with POS and CEFR band A1–C2 from two pinned public CSVs, via a CLI command, with tests that never need the network.
2. **How is it done today, and what are the limits of current practice?** Product specs name CEFR-J + Octanove, and research documents URLs, but the package only has a stub CLI. There is no pin, cache, normalize step, or spine artifact.
3. **What is new in our approach and why do we think it will succeed?** A small stdlib pipeline: pin manifest → cache/optional fetch → normalize/merge with explicit collision rules → `spine.csv` + `manifest.json`. Sources are small CSVs; behavior is fully fixture-testable.
4. **Who cares? If we are successful, what difference will it make?** Phase 2 enrichment and later `.apkg` packing get a stable inventory join key without re-litigating spine membership.
5. **What are the risks?** Upstream CSV drift (caught by sha256); lemma×POS overlaps between CEFR-J and Octanove (handled by CEFR-J-wins); POS string inconsistency across sources (accepted—store as-is); accidental network in CI (forbidden—fixtures only in tests).
6. **How much will it cost?** Negligible disk/CPU; two CSV downloads occasionally for operators; zero new runtime dependencies; no LLM tokens.
7. **How long will it take?** One focused implementation PR after review unlocks tasks (on the order of a short apply session).
8. **What are the mid-term and final "exams" to check for success?** Pytest golden fixtures + checksum-failure cases; `ruff check`, `ruff format --check`, `ty check`, `pytest` green; manual `anki-decks spine build` against cache produces `spine.v1` manifest and non-empty `spine.csv` covering bands A1–C2 when full pins are present.

### 2. System Architecture & Component Interaction

```text
  pins.json (package data)
        |
        v
  +-------------+     miss/mismatch + net   +----------+
  | ensure_cache| ------------------------> | urllib   |
  | sha256+URL  | <------------------------ | allowlist|
  +------+------+                          +----------+
         |
         v
  +-------------+     CEFR-J first      +------------------+
  | load_profile| --------------------> | dict[(lemma,pos)]|
  | + merge     |     then Octanove     | first / CEFR-J   |
  +------+------+                       +--------+---------+
         |                                       |
         v                                       v
  data/spine/spine.csv              data/spine/manifest.json
         ^
         |
  anki-decks spine build [--cache-dir] [--output-dir] [--offline]
```

* **Component Responsibilities:**
  * `pins.json` — static pin records shipped with the package (id, filename, commit-pinned url, sha256, license, attribution).
  * `ingest.py` — cache ensure, download gates, CSV load/merge, artifact write, `build_spine` orchestration.
  * `model.py` — dataclasses and error types only.
  * CLI — argparse subparsers wiring flags into `build_spine(...)`.
* **Protocol & API Contracts:**
  * Public function: `build_spine(*, cache_dir: Path, output_dir: Path, offline: bool, pins: Sequence[Pin] | None = None) -> BuildResult`.
  * Errors: `SpineError` base; subclasses `ChecksumError`, `MissingSourceError`, `FetchError`, `SchemaError`. CLI maps any `SpineError` to exit code `1` and one stderr line `error: {exc}`.
  * `ChecksumError` message: `checksum mismatch for pin {id} ({filename}): expected {expected_sha256}, got {actual_sha256}`.
  * `MissingSourceError` message: `missing cached source for pin {id}: {cache_path} (offline or unavailable)`.
  * `FetchError` message: `failed to download pin {id} from {url}: {reason}`.
  * `SchemaError` message must be one of:
    * `source {filename} missing required column(s): {comma-separated names}`
    * `source {filename} has disallowed CEFR {cefr} for provenance {provenance}`
    * `spine requires at least one C2 row from octanove`
    * `unsafe pin filename: {filename}`
    * `pins must include cefrj and octanove`
  * Output CSV header exactly: `lemma,pos,cefr,provenance`.
  * Manifest keys: `schema_version`, `columns` (exactly `["lemma","pos","cefr","provenance"]`), `pins` (list of `{id,url,sha256,filename,license,attribution}`), `row_count`, `collisions_in_file`, `collisions_cross_source`.
  * Constants in `model.py`: `SCHEMA_VERSION = "spine.v1"`; `ALLOWED_HOSTS = frozenset({"raw.githubusercontent.com"})`; `MAX_DOWNLOAD_BYTES = 32 * 1024 * 1024`; `CEFRJ_BANDS = frozenset({"A1","A2","B1","B2"})`; `OCTANOVE_BANDS = frozenset({"C1","C2"})`; `REQUIRED_COLUMNS = ("headword","pos","CEFR")`. Commit id lives only inside `pins.json` URLs/attribution (no duplicate constant).

### 3. Decisions & Trade-offs Weighed

* **Decision 1: Raw OLP pins, not HF merge** — explore + proposal; controlled collisions.
* **Decision 2: Hybrid cache + fixtures** — CI offline; operators fetch on miss/mismatch. Contest full CSV vendoring for this change (explore chose hybrid).
* **Decision 3: CSV + manifest.json under `data/spine/`** — inspectable goldens.
* **Decision 4: Stdlib only** — no httpx/pandas/Click.
* **Decision 5: Collision policy CEFR-J wins / in-file first-wins** — earlier teaching band for overlaps. Explicit product-compatible exception: Octanove still supplies C1/C2-only identities and all C2-labeled retained rows originate from Octanove when not overridden by a CEFR-J overlap (overlaps keep CEFR-J’s A1–B2 label by design).
* **Decision 6: cwd-relative defaults** — `data/cache/spine/`, `data/spine/`; flags override.
* **Decision 7: Two Python modules + pins.json** — `model.py` + `ingest.py` (+ `__init__.py`). Rejected six-file split as YAGNI.
* **Decision 8: One `load_profile`** — shared CSV mapping; provenance parameter selects allowed CEFR band set.
* **Decision 9: No `bands` map in manifest** — YAGNI; C2 presence enforced by schema check; optional band histograms deferred.
* **Decision 10: Keep nested `spine build`** — matches ROADMAP naming; second spine verb may arrive later.
* **Decision 11: License fields on pins/manifest; full NOTICE deferred** — Phase 2/redistributable deck still owns co-shipped NOTICE; spine records attribution machine-readably now.
* **Decision 12: Commit-pinned raw.githubusercontent.com URLs** — immutable object path + sha256 of bytes.
* **Decision 13: Online mismatch re-fetches once** — not hard-fail-before-refresh; fail if offline mismatch or post-fetch digest still wrong (aligned Stage 2; contested Stage 1 hard-fail-only).

---

## Detailed Implementation Plan

<!-- CRITICAL: Semantic split boundary line. Content below this header is DetailedRange. -->
<!-- ZERO-DECISION RULE: Leave zero choices open to the implementer. -->

### 4. Target Scope & File Boundary Allowlist

* **New Files to Create:**
  * `src/anki_decks/spine/__init__.py` — export `build_spine`, `SpineError`, `BuildResult`, `Pin`, `SpineRow`.
  * `src/anki_decks/spine/pins.json` — exact pin objects from Step 0/1.
  * `src/anki_decks/spine/model.py` — `Pin`, `SpineRow`, `BuildResult`, exception types.
  * `src/anki_decks/spine/ingest.py` — `load_pins`, `ensure_cached`, `load_profile`, `merge_rows`, `write_artifacts`, `build_spine`.
  * `tests/fixtures/spine/cefrj_sample.csv` — CEFR-J-shaped; include `anchor,noun,B2`, `hello,noun,A1`, and one CEFR-J in-file duplicate identity.
  * `tests/fixtures/spine/octanove_sample.csv` — include overlapping `anchor,noun,C1`, duplicate `cast,verb,C1` twice, `zeitgeist,noun,C2`.
  * `tests/fixtures/spine/expected_spine.csv` — golden merge output.
  * `tests/test_spine_normalize.py` — load/merge/collision/band/schema unit tests.
  * `tests/test_spine_cache.py` — checksum, offline miss, filename escape rejection, URL allowlist rejection, redirect rejection, oversize rejection (no network).
  * `tests/test_spine_build.py` — e2e `build_spine` via `pins=`; CLI success via monkeypatch of `load_pins` only; CLI fail offline; assert output header `lemma,pos,cefr,provenance`; fixture sources include `REQUIRED_COLUMNS`.
* **Existing Files to Modify:**
  * `src/anki_decks/cli.py` — `spine` → `build` with `--cache-dir`, `--output-dir`, `--offline`; bare `main([]) == 0`.
  * `tests/test_cli.py` — help mentions `spine`.
  * `.gitignore` — **append** (do not replace existing entries) the two lines `data/cache/` and `data/spine/` if absent.
  * `README.md` — add spine build notes under existing `## CLI` (do not rename the heading).
  * `pyproject.toml` — hatch force-include for `pins.json` only (no new runtime deps).
* **Explicitly Prohibited Files:**
  * `openspec/config.yaml`; living `openspec/specs/**` (archive-time only).
  * Enrichment/packer modules; full project `NOTICE` drafting; LexiCore; HF merge code.
  * Runtime dependency additions beyond existing tool deps.
  * `.env`, `.env.example`.

### 5. Step-by-Step Execution Logic

#### Step 0: Pin digests (locked)

Verified against OLP commit `d4e45b75b38f27b30dfc5c44d8c571aec7e7092f` (raw bytes fetched 2026-12-09):

* `cefrj-vocabulary-profile-1.5.csv` → `b0dd3c635f1c9a4fdf1490c7e5b7c48e8bbe55b652ad0c9860a95f98e10ae498`
* `octanove-vocabulary-profile-c1c2-1.0.csv` → `18c33a407f2f89f7b8de9671c6d45fe3ea0bce45e7d2d7dcaab48d73e0f7b380`

Apply MUST write these exact digests into `pins.json`. Re-fetch only to confirm; do not invent new digests unless intentionally bumping the commit in `pins.json` URLs in a superseding change.

#### Step 1: Data models & pins

* `model.py` defines constants from Protocol plus:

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
class SpineRow:
    lemma: str
    pos: str
    cefr: str
    provenance: str


@dataclass(frozen=True, slots=True)
class BuildResult:
    row_count: int
    collisions_in_file: int
    collisions_cross_source: int
    output_dir: Path


class SpineError(Exception): ...


class ChecksumError(SpineError): ...


class MissingSourceError(SpineError): ...


class FetchError(SpineError): ...


class SchemaError(SpineError): ...
```

* `ingest.py` defines `load_pins() -> list[Pin]` reading package `pins.json` via `importlib.resources`.
* `pins.json` exact content:

```json
{
  "pins": [
    {
      "id": "cefrj",
      "filename": "cefrj-vocabulary-profile-1.5.csv",
      "url": "https://raw.githubusercontent.com/openlanguageprofiles/olp-en-cefrj/d4e45b75b38f27b30dfc5c44d8c571aec7e7092f/cefrj-vocabulary-profile-1.5.csv",
      "sha256": "b0dd3c635f1c9a4fdf1490c7e5b7c48e8bbe55b652ad0c9860a95f98e10ae498",
      "license": "CEFR-J citation required (TUFS copyright; free research/commercial use with citation)",
      "attribution": "CEFR-J Vocabulary Profile 1.5, Tono Laboratory, TUFS; via openlanguageprofiles/olp-en-cefrj@d4e45b75b38f27b30dfc5c44d8c571aec7e7092f"
    },
    {
      "id": "octanove",
      "filename": "octanove-vocabulary-profile-c1c2-1.0.csv",
      "url": "https://raw.githubusercontent.com/openlanguageprofiles/olp-en-cefrj/d4e45b75b38f27b30dfc5c44d8c571aec7e7092f/octanove-vocabulary-profile-c1c2-1.0.csv",
      "sha256": "18c33a407f2f89f7b8de9671c6d45fe3ea0bce45e7d2d7dcaab48d73e0f7b380",
      "license": "CC BY-SA 4.0",
      "attribution": "Octanove Vocabulary Profile C1/C2 1.0; via openlanguageprofiles/olp-en-cefrj@d4e45b75b38f27b30dfc5c44d8c571aec7e7092f"
    }
  ]
}
```

* Hatch force-include:

```toml
[tool.hatch.build.targets.wheel.force-include]
"src/anki_decks/spine/pins.json" = "anki_decks/spine/pins.json"
```

#### Step 2: Ingest helpers + unit tests

All runtime logic in `ingest.py` (besides types/constants in `model.py`):

* Cache path: `target = cache_dir / pin.filename` only after `Path(pin.filename).name == pin.filename` and filename not in `("", ".", "..")`; else `SchemaError` `unsafe pin filename: {filename}`. (Basename gate only—no extra resolve/`is_relative_to` framework.)
* `ensure_cached(pin, cache_dir, *, offline)`:
  1. `cache_dir.mkdir(parents=True, exist_ok=True)`; compute `target` as above.
  2. If target exists and hash matches → return target.
  3. If target exists, hash mismatches, offline → `ChecksumError`.
  4. If missing and offline → `MissingSourceError`.
  5. Else `_download(pin) -> bytes` then write `{target.name}.tmp` under `cache_dir`, verify hash, `os.replace`, return target. Post-fetch mismatch → unlink temp, `ChecksumError`.
* `_download(pin) -> bytes`:
  * Parse `urllib.parse.urlparse(pin.url)`; require `scheme == "https"` and `hostname in ALLOWED_HOSTS` else `FetchError` reason `url not allowlisted`.
  * Build an opener that **does not follow redirects** (install `HTTPRedirectHandler` that raises `FetchError` reason `redirect not allowed` on redirect). Trusted pins are direct raw.githubusercontent.com objects; redirects are out of scope.
  * `urlopen(..., timeout=60)`; read in chunks of `65536` bytes; if cumulative > `MAX_DOWNLOAD_BYTES` → `FetchError` reason `response exceeds 33554432 bytes`.
  * `OSError` / `URLError` / `HTTPError` → `FetchError`.
* `load_profile(path: Path, *, provenance: str, source_filename: str) -> list[SpineRow]`:
  * Open with `path.open(encoding="utf-8", newline="")`.
  * `allowed = CEFRJ_BANDS if provenance == "cefrj" else OCTANOVE_BANDS`.
  * `reader = csv.DictReader(f)` (excel dialect defaults).
  * `missing = [c for c in REQUIRED_COLUMNS if c not in (reader.fieldnames or [])]`; if missing → raise `SchemaError(f"source {source_filename} missing required column(s): {', '.join(missing)}")`.
  * For each row: `headword = (row.get("headword") or "").strip()`; `pos = (row.get("pos") or "").strip()`; `cefr = (row.get("CEFR") or "").strip()`; skip if any empty; if `cefr not in allowed` → raise `SchemaError(f"source {source_filename} has disallowed CEFR {cefr} for provenance {provenance}")`; else append `SpineRow(lemma=headword.lower(), pos=pos, cefr=cefr, provenance=provenance)` (stored pos/cefr are the stripped values).
* `merge_rows(cefrj_rows, octanove_rows) -> tuple[list[SpineRow], int, int]` — CEFR-J first; cross-source no replace; in-file first-wins.
* `write_artifacts(rows: list[SpineRow], pins: Sequence[Pin], output_dir: Path, *, collisions_in_file: int, collisions_cross_source: int) -> None`:
  * `csv_tmp = output_dir / "spine.csv.tmp"`; `manifest_tmp = output_dir / "manifest.json.tmp"`; `csv_final = output_dir / "spine.csv"`; `manifest_final = output_dir / "manifest.json"`.
  * Fully write both temps first; then `os.replace(csv_tmp, csv_final)` then `os.replace(manifest_tmp, manifest_final)`.
  * CSV: `newline=""`, `encoding="utf-8"`, header `lemma,pos,cefr,provenance`, trailing `\n`.
  * Manifest: `json.dump({...}, indent=2, sort_keys=True)` + trailing `\n`; include `schema_version`, `columns=["lemma","pos","cefr","provenance"]`, pins list entries with `id,url,sha256,filename,license,attribution`, `row_count`, `collisions_in_file`, `collisions_cross_source`. No `bands` key.
  * A crash between the two replaces may leave a mismatched pair; a later successful build repairs it.
* `build_spine(*, cache_dir, output_dir, offline, pins=None) -> BuildResult`:
  1. `pin_list = list(pins) if pins is not None else load_pins()`.
  2. If `len(pin_list) != 2` or `{p.id for p in pin_list} != {"cefrj", "octanove"}` → raise `SchemaError("pins must include cefrj and octanove")` (no extra pins allowed).
  3. `by_id = {p.id: p for p in pin_list}`; `ensure_cached` each; `cefrj_rows = load_profile(path_cefrj, provenance="cefrj", source_filename=by_id["cefrj"].filename)`; same for octanove.
  4. `rows, c_in, c_cross = merge_rows(...)`; if no row with `cefr=="C2"` and `provenance=="octanove"` → raise `SchemaError("spine requires at least one C2 row from octanove")`.
  5. `output_dir.mkdir(parents=True, exist_ok=True)`; `write_artifacts(rows, pin_list, output_dir, collisions_in_file=c_in, collisions_cross_source=c_cross)`; return `BuildResult(row_count=len(rows), collisions_in_file=c_in, collisions_cross_source=c_cross, output_dir=output_dir)`.
* Exact fixture files (UTF-8, trailing newline on last line):

`tests/fixtures/spine/cefrj_sample.csv`:

```csv
headword,pos,CEFR,CoreInventory 1,CoreInventory 2,Threshold
hello,noun,A1,,,
anchor,noun,B2,,,
anchor,noun,B2,,,
Abandon,verb,B1,,,
```

`tests/fixtures/spine/octanove_sample.csv`:

```csv
headword,pos,CEFR,notes
anchor,noun,C1,
cast,verb,C1,first
cast,verb,C1,second
zeitgeist,noun,C2,
```

`tests/fixtures/spine/expected_spine.csv`:

```csv
lemma,pos,cefr,provenance
hello,noun,A1,cefrj
anchor,noun,B2,cefrj
abandon,verb,B1,cefrj
cast,verb,C1,octanove
zeitgeist,noun,C2,octanove
```

Expected counters for this merge: `row_count=5`, `collisions_in_file=2` (CEFR-J second `anchor` + Octanove second `cast`), `collisions_cross_source=1` (`anchor`).
* Offline happy-path seeding (exact):
  1. Copy `cefrj_sample.csv` → `{cache_dir}/cefrj-vocabulary-profile-1.5.csv` and `octanove_sample.csv` → `{cache_dir}/octanove-vocabulary-profile-c1c2-1.0.csv`.
  2. Build `pins=[Pin(id="cefrj", filename="cefrj-vocabulary-profile-1.5.csv", url="https://raw.githubusercontent.com/openlanguageprofiles/olp-en-cefrj/d4e45b75b38f27b30dfc5c44d8c571aec7e7092f/cefrj-vocabulary-profile-1.5.csv", sha256=<sha256 of copied cefrj fixture bytes>, license="test", attribution="test"), Pin(... octanove ... sha256=<sha256 of copied octanove fixture bytes>...,)]`.
  3. Call `build_spine(cache_dir=..., output_dir=..., offline=True, pins=pins)` — no monkeypatch of `load_pins`.
* Include cases: collisions/golden vs `expected_spine.csv`; empty CEFR skip; disallowed band; missing column; unsafe filename (`../x.csv`); non-allowlisted URL; redirect-not-allowed (simulate via handler or stub); oversize download; offline miss; source fixture headers contain each of `REQUIRED_COLUMNS`; output header is `lemma,pos,cefr,provenance`.
* Verify: `uv run ruff check src tests && uv run ruff format --check src tests && uv run ty check && uv run pytest tests/test_spine_normalize.py tests/test_spine_cache.py -q`.

#### Step 3: CLI wiring

* `cli.py`:
  * `subparsers = parser.add_subparsers(dest="command")`.
  * `spine_parser = subparsers.add_parser("spine")`; `spine_sub = spine_parser.add_subparsers(dest="spine_command", required=True)`.
  * `build_parser = spine_sub.add_parser("build")` with:
    * `--cache-dir` `type=Path` default `Path("data/cache/spine")`
    * `--output-dir` `type=Path` default `Path("data/spine")`
    * `--offline` `action="store_true"` default `False`
  * Dispatch: `command is None` → return `0` (no stdout required). `command=="spine"` and `spine_command=="build"` → `build_spine(cache_dir=args.cache_dir, output_dir=args.output_dir, offline=args.offline)` (pins default `None` → `load_pins()`); success → return `0` with no required stdout; `SpineError` → stderr `error: {exc}` return `1`.
  * Argparse failures (`spine` without `build`, bad flags) propagate as non-zero `SystemExit` from `parse_args` — keep default argparse behavior.
* `tests/test_cli.py`: root `--help` contains `spine`; `main(["spine", "--help"])` exits 0 and stdout contains `build`.
* `tests/test_spine_build.py`:
  * API e2e: fixture seeding + `build_spine(..., pins=pins, offline=True)` as in Step 2 (no `load_pins` monkeypatch).
  * CLI success offline (**chosen**): seed cache with fixture files under pin filenames; `monkeypatch.setattr("anki_decks.spine.ingest.load_pins", lambda: pins)` where `pins` are the fixture Pins from Step 2; then `main(["spine", "build", "--cache-dir", str(cache), "--output-dir", str(out), "--offline"]) == 0`. This monkeypatch is allowed **only** for the CLI wiring test (CLI has no pins flag).
  * CLI failure: empty cache + `--offline` → exit `1`, stderr startswith `error:`.
  * Assert manifest `columns`, counters, and C2 present on API e2e.
* `.gitignore`: append `data/cache/` and `data/spine/` if missing; preserve all existing entries.
* README under existing `## CLI`: add `uv run anki-decks spine build`, `--offline`, default dirs, cwd-relative note.
* After tests pass, optional: `uv build` and confirm wheel contains `anki_decks/spine/pins.json` (not required for §6 gate but recommended once during apply).
* Verify §6.

### 6. Verification Commands & Regression Tests

```bash
uv run ruff check src tests
uv run ruff format --check src tests
uv run ty check
uv run pytest
```

Optional operator smoke (network allowed, not required for apply done):

```bash
uv run anki-decks spine build
test -f data/spine/spine.csv && test -f data/spine/manifest.json
```
