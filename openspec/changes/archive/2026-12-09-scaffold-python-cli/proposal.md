# Proposal

## Why

The repository has OpenSpec context and research, but no installable Python package, toolchain config, or entrypoint. Without a minimal project scaffold, later dictionary-to-Anki work has nowhere coherent to land, and leftover lingua/Deepseek env docs mislead contributors about product requirements.

## What Changes

- Add a uv-managed Python project (`pyproject.toml`) targeting CPython 3.14+ with Ruff, ty, and pytest configured as project tools
- Introduce package layout under `src/anki_decks/` and a minimal console entrypoint `anki-decks` that supports `--help` and exits successfully with no further arguments beyond help
- Add a smoke test covering CLI help/success exit
- Rewrite `.env.example` to drop the leftover lingua/Postgres/Deepseek stack while keeping a thin template so `ensure-env.sh` can still materialize `.env`
- Replace the placeholder README with a short project description and how to sync, run the CLI, and run checks
- Expand `.gitignore` as needed for Python/uv artifacts (keep ignoring `.env`)

## Capabilities

### New Capabilities

- `cli`: Command-line entrypoint for the anki-decks tool (invocation names, help, and success exit behavior for the initial scaffold)

### Modified Capabilities

- (none)

## Impact

- New files: `pyproject.toml`, `src/anki_decks/`, `tests/`, updated `README.md`, rewritten `.env.example`, possibly `.gitignore`
- No runtime third-party dependencies for the CLI (stdlib only); Ruff, ty, and pytest as development/tool dependencies via uv
- Out of scope: dictionary loading, enrichment, Anki/.apkg export, note templates, LLM/database services, CI workflows, and fixing unrelated leftover references in `.devcontainer/post-create.sh` (e.g. missing `scripts/quality/`) unless they block this scaffold
