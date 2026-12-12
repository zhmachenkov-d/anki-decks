# Proposal: Wire CLI build pipeline

- **Author:** agent (Phase 5 from ROADMAP.md; operator choice 2026-12-12: top-level `build` + documented staged chain)
- **Date:** 2026-12-12
- **Status:** In Review

## 1. Executive Summary & Problem Statement

Stages `spine` → `enrich` → `notes` → `pack` already exist as separate CLI groups, but operators must remember default path wiring by hand and README still describes a scaffold-only project. Without a single offline-friendly entrypoint and a fixture e2e that proves the chain, Phase 5’s “documented CLI path that rebuilds a fixture deck deterministically” is unmet. This change adds top-level `anki-decks build`, keeps every stage command, documents both paths, and adds a no-network pipeline test.

## 2. Six-Lens Shootdown Analysis

- **Contrarian / YAGNI:** Documenting the four commands alone would meet a literal README exit, but Phase 4 explicitly deferred a unified `build` here and operators still assemble path defaults incorrectly. A thin `pipeline.run_pipeline` that calls existing `build_*` functions in order is less code than a second packaging stack and avoids inventing a workflow DSL. No new runtime dependency. Shared default path constants in `pipeline.py` keep stage CLI defaults and the orchestrator from drifting.
- **Cost, Quota & Token Economics:** Fixture-N only in CI; documented/verified happy path is `--offline` (no network). Orchestrator is O(stages) setup plus existing stage costs. No LLM, no new pins, no CI workflow expansion beyond local `ruff` / `ruff format --check` / `ty` / `pytest`.
- **UX & Developer Ergonomics:** Documented rebuild is `anki-decks build --offline` (plus optional `--notice`). Bare `anki-decks build` without `--offline` may fetch on cache miss like stage commands — not the CI path. Custom path layouts stay on stage commands. README shows one-shot then staged chain. Failures stop at the first stage and keep existing `error:` stderr lines. NOTICE path is validated before stages run so missing NOTICE fails fast.
- **Migration & Backward Compatibility:** Stage commands, defaults, artifacts, and bare/`--help`/`--version` behavior stay unchanged. Top-level `build` is additive. Bare `anki-decks` remains a no-op success (must not start the pipeline). Concurrent `build` processes on the same cwd tree are unsupported (same temp-replace races as stages today).
- **Observability & SRE Debuggability:** On success, each stage already writes its own `manifest.json`; pack remains the redistributable directory. Pipeline failure is the failing stage’s existing error — no silent continue. No required per-stage progress lines in this change.
- **Long-Term Tech Debt:** Orchestration lives in `src/anki_decks/pipeline.py` calling public `build_*` APIs — no parallel mapper. Do not invent `--data-dir` remapping or partial-stage resume in v1. Phase 6 scale/QA stays out. No `product` spec delta.

## 3. Goals vs. Non-Goals

- **In-Scope Goals:**
  - Add top-level `anki-decks build` that runs spine → enrich → notes → pack in order using shared default `data/…` paths (and default `NOTICE`).
  - Propagate `--offline` to spine and enrich; accept `--notice` for pack; preflight that `--notice` exists before any stage; do not re-expose every stage path flag on the orchestrator.
  - Preserve all existing stage groups (`spine`/`enrich`/`notes`/`pack` `build`) with current flags and behavior (defaults sourced from the same path constants as the pipeline).
  - Document both the one-shot and the staged chain in README; lead with `build --offline`; replace scaffold-only wording; note offline needs warm spine cache + FreeDict in enrichment cache (`tatoeba_pairs` may materialize from the package bundle).
  - Fixture/offline e2e: warm-cache success writes listed artifacts; empty spine cache and empty FreeDict enrichment cache fail with exit 1 + `error:` without updating pack outputs; help via `anki-decks build --help` lists `--offline` / `--notice`.
  - Verify with `ruff check`, `ruff format --check`, `ty check`, and `pytest`.
- **Out-of-Scope Non-Goals:**
  - Phase 6 full-corpus scale, coverage reports, Tatoeba dump, forms/gender/audio.
  - New runtime dependencies; CI GitHub Actions expansion; AnkiWeb publish.
  - Partial rebuild / stage skip flags / watch mode / parallel stages or concurrent multi-process builds on one tree.
  - Remapping all paths via a single `--data-dir` (operators use stage commands for custom layouts / non-repo cwd).
  - Changing spine/enrich/notes/pack mapping, pins, note model, or apkg hierarchy.
  - Making bare `anki-decks` run the pipeline.
  - `product` capability delta; online/network e2e in CI.
  - Dedicated pipeline scenarios for notes-stage or pack-stage failures (covered by existing stage CLI tests; pipeline e2e covers spine miss, FreeDict miss, missing NOTICE, and warm success).

## 4. Alternatives Weighed

- **Alternative 1:** README + e2e shell of four commands only (no top-level `build`). - **Rejected by author:** Operator chose both; Phase 4 left unified `build` for Phase 5.
- **Alternative 2:** Top-level `build` only, drop or hide stage commands. - **Rejected by author:** Stage commands remain the debugging and custom-path interface; operator chose both.
- **Alternative 3:** Mirror every stage path flag onto `build`. - **Rejected by author:** Duplicates argparse surface and path graph; custom layouts use stages.
- **Alternative 4:** Replace groups with a single opaque makefile/script outside the package. - **Rejected by author:** Product CLI is the operator surface; keep orchestration inside `anki-decks`.
- **Alternative 5:** Default `--offline` true / forbid online `build`. - **Rejected by author:** Stage CLIs default to allow fetch; keep the same default on the orchestrator, but document and test `--offline` as the deterministic path.
- **Alternative 6:** Change bare `anki-decks` to run the pipeline. - **Rejected by author:** Existing scaffold contract is bare = success no-op; must not regress.
- **Alternative 7:** Inline orchestration only in `cli.py` (no `pipeline.py`). - **Rejected by author:** Locked `pipeline.py` for readable `main` and shared path constants; CLI e2e covers the orchestrator (no separate mock-based `run_pipeline` unit suite in this change).

## 5. Affected Capabilities & Specifications

- **New Capabilities:**
  - (none) — orchestration is a CLI concern; stages already have capability specs.
- **Modified Capabilities:**
  - `cli`: Add top-level `build` requirement (ordered spine→enrich→notes→pack, `--offline` / `--notice`, NOTICE preflight, preserve bare/help/version/stage commands); scenarios for help, offline success, spine-cache miss, enrich FreeDict miss, missing NOTICE, notice override, and stage commands remaining.
  - `product`: **No delta** — one-shot rebuild is operator/CLI documentation, not a new product constraint.

## 6. Target Impact & File Boundary

- **Affected Services / Modules:** `pipeline.py` (orchestration + shared default path constants); CLI entrypoint; tests for pipeline/CLI; README operator docs. Stage argparse defaults import the shared constants. No stage mapper rewrites.
- **Estimated File Scope:** `src/anki_decks/pipeline.py` (new); `src/anki_decks/cli.py`; `tests/test_pipeline_build.py` (new); `tests/test_cli.py`; `README.md`. No pin/NOTICE content edits, no genanki2 changes, no `openspec/config.yaml` edits in apply.
