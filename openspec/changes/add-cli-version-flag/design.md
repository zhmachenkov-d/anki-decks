# Technical Design: CLI `--version` flag

- **Status:** In Review
- **Target Release:** onboard tutorial / scaffold polish

---

## Part 1: Feature Architecture (FeatureRange)

### 1. Heilmeier Catechism & Problem Context

1. **What are we trying to do?** Let users print the installed `anki-decks` version from the CLI as `anki-decks <version>` and exit successfully.
2. **How is it done today, and what are the limits of current practice?** `__version__` exists on the package; the argparse CLI has no version flag, so users must inspect Python metadata or source.
3. **What is new in our approach and why do we think it will succeed?** Wire stdlib `argparse` `action="version"` to `anki_decks.__version__`—the documented pattern for this exact UX.
4. **Who cares? If we are successful, what difference will it make?** Faster support triage and scriptable version checks without changing the export pipeline.
5. **What are the risks?** `pyproject.toml` `version` and `__version__` can already drift; this change does not fix that scaffold debt. CLI reads only `__version__`.
6. **How much will it cost?** Near-zero runtime cost; no new dependencies; one small test.
7. **How long will it take?** Minutes of implementation once review unlocks tasks.
8. **What are the mid-term and final "exams" to check for success?** `main(["--version"])` exits 0 with stdout exactly `f"anki-decks {__version__}"`; `ruff check`, `ruff format --check`, `ty check`, and `pytest` pass.

### 2. System Architecture & Component Interaction

```
user --version
    → anki_decks.cli.main  (console script or python -m anki_decks → same main)
        → build_parser()
            → argparse action="version"
                → version=f"%(prog)s {__version__}"
        → SystemExit(0) + one stdout line
```

- **Component Responsibilities:** `cli.build_parser` owns the flag; `__init__.__version__` is what the CLI prints; packaging metadata in `pyproject.toml` is out of sync scope for this change (accepted dual-source scaffold debt). Tests assert stdout and exit via `main(["--version"])`.
- **Protocol & API Contracts:** Long option `--version` only (no `-V`, no `version` subcommand). Output: exactly one line `anki-decks <__version__>`. Exit code 0 via argparse `SystemExit`. No new third-party dependencies.

### 3. Decisions & Trade-offs Weighed

- **Decision 1: Use argparse `action="version"`**
  - **Rationale:** Stdlib handles print + `SystemExit(0)`; matches `--help` patterns already tested.
  - **Trade-off:** Custom formatting beyond the version string is limited (acceptable).
  - **Alternatives Considered:** Manual print in `main`; `importlib.metadata.version("anki-decks")`.

- **Decision 2: Import `__version__` from `anki_decks`; keep `pyproject.toml` untouched**
  - **Rationale:** Avoid duplicating the version literal inside `cli.py`. Do not expand scope into packaging metadata sync.
  - **Trade-off:** Dual sources (`pyproject.toml` vs `__version__`) remain; accepted scaffold debt, not claimed eliminated.
  - **Alternatives Considered:** Hard-code string; read only from packaging metadata; sync both files in this change.

- **Decision 3: Bind output prefix to `prog` via `%(prog)s`**
  - **Rationale:** Keeps printed name aligned with `ArgumentParser(prog="anki-decks")`.
  - **Trade-off:** None material.
  - **Alternatives Considered:** Hard-code `anki-decks` in the version format string.

---

## Detailed Implementation Plan

### 4. Target Scope & File Boundary Allowlist

- **New Files to Create:**
  - _(none)_
- **Existing Files to Modify:**
  - `src/anki_decks/cli.py` — import `__version__`; rewrite `build_parser` as shown below
  - `tests/test_cli.py` — append `test_version_exits_zero` after `test_bare_invocation_exits_zero`
- **Explicitly Prohibited Files:**
  - `src/anki_decks/__init__.py` — do not change `__version__` in this change
  - `pyproject.toml` — no packaging/version sync work
  - Any new export/spine/pipeline modules

### 5. Step-by-Step Execution Logic

#### Step 1: Wire `--version` in the parser

Replace `src/anki_decks/cli.py` contents with exactly:

```python
"""Command-line entrypoint for anki-decks."""

from __future__ import annotations

import argparse
from collections.abc import Sequence

from anki_decks import __version__


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="anki-decks",
        description="Export dictionaries into Anki decks.",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {__version__}",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    parser.parse_args(list(argv) if argv is not None else None)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
```

Do not add `-V`. Do not change `description` text. Leave bare-run behavior unchanged (`main` still returns `0` when no version/help action fires).

#### Step 2: Co-located unit test

In `tests/test_cli.py`, append after `test_bare_invocation_exits_zero`:

```python
def test_version_exits_zero(capsys: pytest.CaptureFixture[str]) -> None:
    from anki_decks import __version__

    with pytest.raises(SystemExit) as exc_info:
        main(["--version"])
    assert exc_info.value.code == 0
    captured = capsys.readouterr()
    assert captured.out.strip() == f"anki-decks {__version__}"
```

Keep existing help and bare-invocation tests unchanged. Module-invocation parity is covered by existing `__main__.py` → `main` wiring plus this `main(["--version"])` unit test; no separate subprocess test is required.

#### Step 3: Verification

Run the commands in §6. Optionally smoke `uv run anki-decks --version` and `uv run python -m anki_decks --version` locally; unit tests are the required gate.

### 6. Verification Commands & Regression Tests

```bash
uv run ruff check
uv run ruff format --check
uv run ty check
uv run pytest
```
