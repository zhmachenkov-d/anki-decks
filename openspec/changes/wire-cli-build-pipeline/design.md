# Technical Design: Wire CLI build pipeline

- **Status:** In Review
- **Target Release:** ROADMAP Phase 5

---

## Part 1: Feature Architecture (FeatureRange)

### 1. Heilmeier Catechism & Problem Context

1. **What are we trying to do?** Give operators one offline-friendly command that rebuilds a deck from pinned caches through pack, while keeping the four stage commands and documenting both paths.
2. **How is it done today, and what are the limits of current practice?** Four separate `* build` groups exist with default `data/…` paths; README still says scaffold-only; no orchestrator; no fixture e2e that proves the chain.
3. **What is new in our approach and why do we think it will succeed?** `pipeline.run_pipeline` calls existing `build_*` APIs using shared default path constants also wired into stage argparse; top-level `anki-decks build --offline` / `--notice` with NOTICE `is_file()` preflight; README leads with offline one-shot then staged chain.
4. **Who cares? If we are successful, what difference will it make?** Operators stop hand-wiring paths; CI can assert a deterministic offline rebuild; Phase 6 reuses this CLI shape.
5. **What are the risks?** cwd-relative defaults (accepted; custom layouts use stages). Offline e2e seeds caches + monkeypatches pin loaders. Concurrent multi-process builds on one tree unsupported.
6. **How much will it cost?** No new third-party dependencies; fixture CPU only; no network in tests.
7. **How long will it take?** One implementation PR after review unlocks tasks.
8. **What are the mid-term and final "exams" to check for success?** `build --help` shows `--offline`/`--notice`; offline spine miss / FreeDict miss / missing NOTICE → exit 1 + `error:` without changing prior `data/pack/deck.apkg`; warm offline success writes the six listed artifacts; bare still 0; `ruff check`, `ruff format --check`, `ty check`, `pytest` green.

### 2. System Architecture & Component Interaction

```text
  anki-decks build [--offline] [--notice PATH]
           |
           v
  run_pipeline: notice is_file → spine → enrich → notes → pack
           |
           v
  data/pack/{deck.apkg,NOTICE,manifest.json}
```

- **Component Responsibilities:** `pipeline` owns path constants, NOTICE preflight (`is_file()`), call order. Stages own mapping/IO (pack already temp+replace). `cli` parses `build`, calls `run_pipeline`, maps errors to exit 1 + `error:`.
- **API:**

```python
DEFAULT_NOTICE = Path("NOTICE")
class PipelineError(Exception): ...
def run_pipeline(*, offline: bool = False, notice_path: Path = DEFAULT_NOTICE) -> None: ...
```

Raises `PipelineError(f"missing NOTICE file: {notice_path}")` when `not notice_path.is_file()`; else stage exceptions unchanged.

### 3. Decisions & Trade-offs Weighed

1. Top-level `build` + keep stages (operator choice).
2. No path flags on orchestrator; stages keep overrides.
3. Locked `pipeline.py` + shared path constants for stage argparse defaults.
4. Document/test `--offline`; default false matches stages.
5. NOTICE preflight via `is_file()` (same bar as pack’s missing-NOTICE check).
6. No new deps; concurrent same-tree builds unsupported; no `product` delta.

---

## Detailed Implementation Plan

### 4. Target Scope & File Boundary Allowlist

- **New:** `src/anki_decks/pipeline.py`; `tests/test_pipeline_build.py`
- **Modify:** `src/anki_decks/cli.py`; `tests/test_cli.py`; `README.md`
- **Prohibited:** `openspec/config.yaml`; living `openspec/specs/**`; stage mapper rewrites; dependency/CI/`.env*`/Phase 6/`product` edits

### 5. Step-by-Step Execution Logic

#### Step 1: Create `src/anki_decks/pipeline.py`

Exact module contents:

```python
"""Top-level spine → enrich → notes → pack orchestration."""

from __future__ import annotations

from pathlib import Path

from anki_decks.enrichment import build_enrichment
from anki_decks.notes import build_notes
from anki_decks.pack import build_pack
from anki_decks.spine import build_spine

SPINE_CACHE_DIR = Path("data/cache/spine")
SPINE_OUTPUT_DIR = Path("data/spine")
SPINE_CSV = Path("data/spine/spine.csv")
ENRICH_CACHE_DIR = Path("data/cache/enrichment")
ENRICH_OUTPUT_DIR = Path("data/enrich")
NOTES_OUTPUT_DIR = Path("data/notes")
PACK_OUTPUT_DIR = Path("data/pack")
DEFAULT_NOTICE = Path("NOTICE")


class PipelineError(Exception):
    """Orchestrator-level failure (missing NOTICE before stages)."""


def run_pipeline(*, offline: bool = False, notice_path: Path = DEFAULT_NOTICE) -> None:
    if not notice_path.is_file():
        raise PipelineError(f"missing NOTICE file: {notice_path}")
    build_spine(
        cache_dir=SPINE_CACHE_DIR,
        output_dir=SPINE_OUTPUT_DIR,
        offline=offline,
    )
    build_enrichment(
        spine_path=SPINE_CSV,
        cache_dir=ENRICH_CACHE_DIR,
        output_dir=ENRICH_OUTPUT_DIR,
        offline=offline,
    )
    build_notes(
        spine_path=SPINE_CSV,
        enrich_dir=ENRICH_OUTPUT_DIR,
        output_dir=NOTES_OUTPUT_DIR,
    )
    build_pack(
        notes_dir=NOTES_OUTPUT_DIR,
        output_dir=PACK_OUTPUT_DIR,
        notice_path=notice_path,
    )
```

Verify: `uv run ty check`.

#### Step 2: Wire `src/anki_decks/cli.py`

1. Keep existing stage error imports. Add:

```python
from anki_decks.pipeline import (
    DEFAULT_NOTICE,
    ENRICH_CACHE_DIR,
    ENRICH_OUTPUT_DIR,
    NOTES_OUTPUT_DIR,
    PACK_OUTPUT_DIR,
    PipelineError,
    SPINE_CACHE_DIR,
    SPINE_CSV,
    SPINE_OUTPUT_DIR,
    run_pipeline,
)
```

2. In `build_parser()`, immediately after `subparsers = parser.add_subparsers(dest="command")`, insert the top-level build parser **before** the `spine` parser:

```python
build_cmd = subparsers.add_parser("build")
build_cmd.add_argument("--offline", action="store_true", default=False)
build_cmd.add_argument("--notice", type=Path, default=DEFAULT_NOTICE)
```

3. Replace every stage argparse path default with the matching constant:

| Parser flag                 | Constant            |
| --------------------------- | ------------------- |
| `spine build --cache-dir`   | `SPINE_CACHE_DIR`   |
| `spine build --output-dir`  | `SPINE_OUTPUT_DIR`  |
| `enrich build --spine`      | `SPINE_CSV`         |
| `enrich build --cache-dir`  | `ENRICH_CACHE_DIR`  |
| `enrich build --output-dir` | `ENRICH_OUTPUT_DIR` |
| `notes build --spine`       | `SPINE_CSV`         |
| `notes build --enrich-dir`  | `ENRICH_OUTPUT_DIR` |
| `notes build --output-dir`  | `NOTES_OUTPUT_DIR`  |
| `pack build --notes-dir`    | `NOTES_OUTPUT_DIR`  |
| `pack build --output-dir`   | `PACK_OUTPUT_DIR`   |
| `pack build --notice`       | `DEFAULT_NOTICE`    |

4. In `main`, immediately after `if args.command is None: return 0`, insert the build branch **before** the spine branch:

```python
if args.command == "build":
    try:
        run_pipeline(offline=args.offline, notice_path=args.notice)
    except (PipelineError, SpineError, EnrichmentError, NotesError, PackError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return 0
```

Leave bare-invocation and stage branches otherwise unchanged.

#### Step 3: Tests

**`tests/test_cli.py`** — append:

```python
def test_root_help_lists_build(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as exc_info:
        main(["--help"])
    assert exc_info.value.code == 0
    assert "build" in capsys.readouterr().out


def test_build_help_mentions_flags(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as exc_info:
        main(["build", "--help"])
    assert exc_info.value.code == 0
    out = capsys.readouterr().out
    assert "--offline" in out
    assert "--notice" in out
    assert "--cache-dir" not in out
    assert "--spine" not in out
    assert "--enrich-dir" not in out
    assert "--notes-dir" not in out


def test_bare_invocation_skips_pipeline(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.chdir(tmp_path)
    assert main([]) == 0
    assert not (tmp_path / "data" / "spine" / "spine.csv").exists()
    assert not (tmp_path / "data" / "pack" / "deck.apkg").exists()
```

Keep existing `test_bare_invocation_exits_zero` (repo cwd). The new chdir test locks the MODIFIED bare scenario against accidental pipeline dispatch.

**`tests/test_pipeline_build.py`** — new file. Use local helpers (do not import other test modules). Exact setup:

```python
from __future__ import annotations

import hashlib
import io
import tarfile
from pathlib import Path

import pytest

from anki_decks.cli import main
from anki_decks.enrichment.ingest import _bundled_pairs_bytes
from anki_decks.enrichment.model import Pin as EnrichPin
from anki_decks.spine.model import Pin as SpinePin

SPINE_FIX = Path(__file__).parent / "fixtures" / "spine"
ENRICH_FIX = Path(__file__).parent / "fixtures" / "enrichment"
PACK_NOTICE = Path(__file__).parent / "fixtures" / "pack" / "NOTICE"
CEFRJ_NAME = "cefrj-vocabulary-profile-1.5.csv"
OCTANOVE_NAME = "octanove-vocabulary-profile-c1c2-1.0.csv"
PIN_URL_BASE = (
    "https://raw.githubusercontent.com/openlanguageprofiles/olp-en-cefrj/"
    "d4e45b75b38f27b30dfc5c44d8c571aec7e7092f"
)
PRIOR_APKG = b"PRIOR_APKG"
ALT_NOTICE_BYTES = b"ALT_NOTICE_BYTES\n"
SUCCESS_PATHS = (
    Path("data/spine/spine.csv"),
    Path("data/enrich/gloss.csv"),
    Path("data/notes/notes.csv"),
    Path("data/pack/deck.apkg"),
    Path("data/pack/NOTICE"),
    Path("data/pack/manifest.json"),
)
```

Helpers:

```python
def _spine_pins(cache_dir: Path) -> list[SpinePin]:
    cache_dir.mkdir(parents=True, exist_ok=True)
    (cache_dir / CEFRJ_NAME).write_bytes((SPINE_FIX / "cefrj_sample.csv").read_bytes())
    (cache_dir / OCTANOVE_NAME).write_bytes(
        (SPINE_FIX / "octanove_sample.csv").read_bytes()
    )
    return [
        SpinePin(
            id="cefrj",
            filename=CEFRJ_NAME,
            url=f"{PIN_URL_BASE}/{CEFRJ_NAME}",
            sha256=hashlib.sha256((cache_dir / CEFRJ_NAME).read_bytes()).hexdigest(),
            license="test",
            attribution="test",
        ),
        SpinePin(
            id="octanove",
            filename=OCTANOVE_NAME,
            url=f"{PIN_URL_BASE}/{OCTANOVE_NAME}",
            sha256=hashlib.sha256((cache_dir / OCTANOVE_NAME).read_bytes()).hexdigest(),
            license="test",
            attribution="test",
        ),
    ]


def _make_freedict_archive(tei_bytes: bytes, dest: Path) -> bytes:
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tarfile.open(dest, mode="w:xz") as tar:
        info = tarfile.TarInfo(name="eng-rus/eng-rus.tei")
        info.size = len(tei_bytes)
        tar.addfile(info, io.BytesIO(tei_bytes))
    return dest.read_bytes()


def _enrich_pins(archive_bytes: bytes) -> list[EnrichPin]:
    pairs = _bundled_pairs_bytes()
    return [
        EnrichPin(
            id="freedict",
            filename="freedict-sample.src.tar.xz",
            url="",
            sha256=hashlib.sha256(archive_bytes).hexdigest(),
            license="test",
            attribution="test",
        ),
        EnrichPin(
            id="tatoeba_pairs",
            filename="tatoeba-en-ru-pairs.tsv",
            url="",
            sha256=hashlib.sha256(pairs).hexdigest(),
            license="test",
            attribution="test",
        ),
    ]


def _seed_prior_apkg(root: Path) -> Path:
    pack = root / "data" / "pack"
    pack.mkdir(parents=True, exist_ok=True)
    apkg = pack / "deck.apkg"
    apkg.write_bytes(PRIOR_APKG)
    return apkg


def _write_notice(root: Path, name: str = "NOTICE", data: bytes | None = None) -> Path:
    path = root / name
    path.write_bytes(PACK_NOTICE.read_bytes() if data is None else data)
    return path
```

Warm both caches:

```python
def _warm_both(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(tmp_path)
    spine_pins = _spine_pins(tmp_path / "data" / "cache" / "spine")
    archive = tmp_path / "data" / "cache" / "enrichment" / "freedict-sample.src.tar.xz"
    archive_bytes = _make_freedict_archive(
        (ENRICH_FIX / "freedict_sample.tei").read_bytes(),
        archive,
    )
    enrich_pins = _enrich_pins(archive_bytes)
    monkeypatch.setattr("anki_decks.spine.ingest.load_pins", lambda: spine_pins)
    monkeypatch.setattr("anki_decks.enrichment.ingest.load_pins", lambda: enrich_pins)
    _write_notice(tmp_path)
```

Shared stderr assert helper used by failure tests:

```python
def _assert_one_error_line(capsys: pytest.CaptureFixture[str]) -> None:
    err = capsys.readouterr().err
    assert err.startswith("error:")
    assert len(err.strip().splitlines()) == 1
```

Also keep existing bare / stage-help coverage (no new tests required beyond confirming they still pass):

- `tests/test_cli.py::test_bare_invocation_exits_zero` covers MODIFIED bare-invocation scenario.
- Existing `test_spine_help_mentions_build`, `test_enrich_help_mentions_build`, `test_notes_help_mentions_build`, `test_pack_help_mentions_build` cover “Stage commands remain”.

Tests:

1. `test_pipeline_offline_empty_spine_cache_fails(tmp_path, monkeypatch, capsys)`:
   - `monkeypatch.chdir(tmp_path)`
   - `(tmp_path / "data" / "cache" / "spine").mkdir(parents=True)`
   - `_write_notice(tmp_path)`; `apkg = _seed_prior_apkg(tmp_path)`
   - `assert main(["build", "--offline"]) == 1`
   - `_assert_one_error_line(capsys)`
   - `assert apkg.read_bytes() == PRIOR_APKG`

2. `test_pipeline_offline_empty_freedict_fails(tmp_path, monkeypatch, capsys)`:
   - `monkeypatch.chdir(tmp_path)`
   - `spine_pins = _spine_pins(tmp_path / "data" / "cache" / "spine")`
   - `monkeypatch.setattr("anki_decks.spine.ingest.load_pins", lambda: spine_pins)`
   - `(tmp_path / "data" / "cache" / "enrichment").mkdir(parents=True)` # no FreeDict archive file
   - `enrich_pins = _enrich_pins(b"missing-body")` # sha256 of these bytes; do **not** write `freedict-sample.src.tar.xz`
   - `monkeypatch.setattr("anki_decks.enrichment.ingest.load_pins", lambda: enrich_pins)`
   - `_write_notice(tmp_path)`; `apkg = _seed_prior_apkg(tmp_path)`
   - `assert main(["build", "--offline"]) == 1`
   - `_assert_one_error_line(capsys)`
   - `assert apkg.read_bytes() == PRIOR_APKG`
   - `assert not (tmp_path / "data" / "notes" / "notes.csv").exists()`
   - `assert not (tmp_path / "data" / "pack" / "NOTICE").exists()` # pack stage not entered; prior apkg only

3. `test_pipeline_missing_notice_fails_before_spine(tmp_path, monkeypatch, capsys)`:
   - `monkeypatch.chdir(tmp_path)`
   - do **not** seed spine cache; do **not** write NOTICE; do **not** monkeypatch `load_pins`
   - `assert main(["build", "--offline", "--notice", "missing-notice.txt"]) == 1`
   - `_assert_one_error_line(capsys)`
   - `assert not (tmp_path / "data" / "spine" / "spine.csv").exists()`

4. `test_pipeline_offline_warm_caches_success(tmp_path, monkeypatch)`:
   - `_warm_both(tmp_path, monkeypatch)`
   - `assert main(["build", "--offline"]) == 0`
   - for `p in SUCCESS_PATHS: assert (tmp_path / p).is_file()`

5. `test_pipeline_notice_flag(tmp_path, monkeypatch)`:
   - `_warm_both(tmp_path, monkeypatch)`
   - `(tmp_path / "ALT_NOTICE").write_bytes(ALT_NOTICE_BYTES)`
   - `assert main(["build", "--offline", "--notice", "ALT_NOTICE"]) == 0`
   - `assert (tmp_path / "data" / "pack" / "NOTICE").read_bytes() == ALT_NOTICE_BYTES`

#### Step 4: README (exact edits)

1. Replace the current intro paragraph (ends with scaffold-stage wording) with:

```markdown
Export English→Anki decks with Russian learner-facing glosses. Spine: CEFR-J (A1–B2) + Octanove (C1–C2) with optional LexiCore-5000 overlay (not a membership filter); packaging is one hierarchical deck (root → CEFR subdecks). Operators rebuild with `anki-decks build` (spine → enrich → notes → pack) or the individual stage commands.
```

2. Under `## CLI`, **insert immediately after** the opening `uv run anki-decks --help` / module / bare notes block (before the `spine build` bullets) these exact lines (no surrounding fence in README):

- Heading line: `One-shot pipeline (cwd-relative `data/…` defaults):`
- A fenced bash block containing exactly:
  - `uv run anki-decks build --offline`
  - `uv run anki-decks build --notice NOTICE`
- Then paragraph: `` `build` runs spine → enrich → notes → pack. Prefer `--offline` for deterministic rebuilds (no network). Without `--offline`, spine/enrich may download on cache miss like the stage commands. Offline requires warm spine pin files under `data/cache/spine` and FreeDict under `data/cache/enrichment` (`tatoeba_pairs` may materialize from the package bundle when missing). Custom path layouts use the stage commands below. ``

3. Delete the sentence that says dictionary export / scaffold is not implemented yet (current README line about bare exit + export not implemented). Keep the rest of the stage-command documentation.

### 6. Verification Commands & Regression Tests

```bash
uv run ruff check
uv run ruff format --check
uv run ty check
uv run pytest
```
