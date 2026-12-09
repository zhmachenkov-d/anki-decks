# Proposal: CLI `--version` flag

- **Author:** onboard tutorial
- **Date:** 2026-12-09
- **Status:** In Review

## 1. Executive Summary & Problem Statement

`anki-decks` exposes `__version__` in the package but the CLI has no `--version`. Users and scripts cannot check the installed package version without inspecting Python metadata. Add a standard argparse `--version` that prints `anki-decks <version>` and exits 0.

## 2. Six-Lens Shootdown Analysis

- **Contrarian / YAGNI:** Needed for a shippable CLI; stdlib `argparse` `action="version"` covers it—no new library.
- **Cost, Quota & Token Economics:** Negligible; one flag, no I/O or network.
- **UX & Developer Ergonomics:** Matches common CLI norms (`prog --version`); output format `anki-decks <__version__>`.
- **Migration & Backward Compatibility:** Additive only; bare run and `--help` unchanged. Automatic argparse help listing of `--version` is allowed.
- **Observability & SRE Debuggability:** Version string helps support and bug reports; no new telemetry.
- **Long-Term Tech Debt:** CLI reads `anki_decks.__version__` only (do not duplicate the literal in `cli.py`). `pyproject.toml` version sync remains accepted scaffold debt outside this change.

## 3. Goals vs. Non-Goals

- **In-Scope Goals:**
  - `--version` prints `anki-decks <version>` to stdout and exits 0
  - Version string comes from `anki_decks.__version__`
  - Automated test covers the flag
- **Out-of-Scope Non-Goals:**
  - Short `-V` alias
  - Subcommands, export pipeline, packaging metadata sync beyond existing `__version__`
  - Changing help text / description copy

## 4. Alternatives Weighed

- **Alternative 1:** Custom print in `main` without `action="version"` — **Rejected by author:** reinventing argparse behavior for no gain
- **Alternative 2:** Read version only from `importlib.metadata` — **Rejected by author:** package already defines `__version__`; dual sources add drift risk for this scaffold

## 5. Affected Capabilities & Specifications

- **New Capabilities:**
  - _(none)_
- **Modified Capabilities:**
  - `cli`: require `--version` behavior and output format

## 6. Target Impact & File Boundary

- **Affected Services / Modules:** CLI entrypoint, CLI tests
- **Estimated File Scope:** `src/anki_decks/cli.py`, `tests/test_cli.py`
