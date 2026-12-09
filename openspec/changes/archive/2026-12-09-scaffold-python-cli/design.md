# Design

## Context

See proposal.md for motivation. The repo has OpenSpec + research and a Python 3.14 / uv-ready devcontainer, but no `pyproject.toml` or application package. `.devcontainer/ensure-env.sh` copies `.env.example` → `.env` when `.env` is missing, so `.env.example` must remain a valid thin template. Leftover lingua/Postgres/Deepseek content in `.env.example` is not product scope.

## Goals / Non-Goals

**Goals:**

- Establish a uv-managed installable package under `src/anki_decks` with console script `anki-decks`
- Wire Ruff (lint + format), ty, and pytest so `uv sync` + check commands are the verification path
- Minimal argparse-based CLI satisfying the `cli` spec (help + bare success exit)
- Thin README and cleaned `.env.example` aligned with this project

**Non-Goals:**

- Dictionary/CEFR pipeline, enrichment, or `.apkg` writing
- CI workflows, pre-commit hooks, or fixing unrelated broken paths in `post-create.sh` (e.g. missing `scripts/quality/`)
- Runtime third-party libraries
- Adopting LLM/database stacks

## Decisions

### 1. Packaging: uv + `src/` layout

- **Choice:** `pyproject.toml` as the single project config; package at `src/anki_decks/`; `requires-python = ">=3.14"`; build backend as uv's default (hatchling via uv init conventions unless uv suggests otherwise at apply time).
- **Why:** Matches project context and keeps imports unambiguous vs a flat layout.
- **Alternatives:** flat `anki_decks/` at repo root — rejected to avoid path clutter next to `openspec/` and `research/`.

### 2. CLI surface: stdlib argparse only

- **Choice:** `cli.py` with `argparse`; `__main__.py` delegates to `main()`; `[project.scripts] anki-decks = "anki_decks.cli:main"`.
- **Why:** Spec needs help + exit 0 only; no justification for Click/Typer yet.
- **Alternatives:** Click/Typer — deferred until subcommands justify them.

### 3. Bare invocation behavior

- **Choice:** No args → exit 0 (optional one-line stdout hint that export is not implemented yet is allowed if kept tiny; prefer silence or a single static line, not an error).
- **Why:** Scaffold must be non-failing without implying a working exporter.
- **Alternatives:** exit 2 "usage" — rejected; would fail smoke tests and feel broken for an intentional stub.

### 4. Tooling as uv dependency groups / tool deps

- **Choice:** Declare Ruff, ty, and pytest as development/tool dependencies in `pyproject.toml` (uv dependency groups). Configure Ruff and pytest in `pyproject.toml`; use `uv run` for checks.
- **Why:** Named toolchain in project context; no Makefile required for v1.
- **Alternatives:** globally assumed tools only — weaker reproducibility in the container.

### 5. Docs and env template

- **Choice:** Rewrite `.env.example` to optional `GH_TOKEN=` (and brief comments that secrets stay local); replace README with product one-liner + `uv sync`, CLI, and check commands.
- **Why:** Keeps `ensure-env.sh` working; removes misleading lingua stack.
- **Alternatives:** delete `.env.example` — breaks `ensure-env.sh` when `.env` is absent.

### 6. Dependencies

- **Runtime:** none (stdlib only).
- **Dev/tool:** `ruff`, `ty`, `pytest` — required to match the stated verification bar; no other packages.

## Risks / Trade-offs

- [post-create still references missing `scripts/quality/`] → Mitigation: leave out of this change; document in proposal Impact; fix in a later chore if post-create fails in fresh clones.
- [Bare CLI success may look “done” to newcomers] → Mitigation: README states scaffold-only; avoid implementing fake export flags.
- [Existing local `.env` may still contain lingua keys] → Mitigation: do not rewrite committed secrets; only change `.env.example`; `.env` stays gitignored.

## Migration Plan

- Greenfield for application code: land via PR on a feature branch.
- After merge: developers run `uv sync`; optional refresh of local `.env` from the new example if they want a clean template.
- Rollback: revert the PR; no data migration.

## Open Questions

- None that block specs or tasks; exact hatchling vs uv-native build table details can follow `uv init` defaults at apply time.
