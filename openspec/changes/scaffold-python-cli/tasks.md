# Tasks

## 1. Project bootstrap

- [x] 1.1 Create `pyproject.toml` for package `anki_decks` (`requires-python >=3.14`, `src/` layout, hatchling/uv build, console script `anki-decks = anki_decks.cli:main`) and verify `uv sync` succeeds
- [x] 1.2 Add Ruff, ty, and pytest as uv dev/tool dependencies with Ruff/pytest config in `pyproject.toml`; verify `uv run ruff --version`, `uv run ty --version`, and `uv run pytest --version` work
- [x] 1.3 Expand `.gitignore` for Python/uv artifacts (keep `.env`); verify `.env` remains ignored and `uv.lock` policy matches the chosen commit convention (commit lockfile if `uv sync` produces one for apps)

## 2. Minimal CLI

- [x] 2.1 Implement `src/anki_decks/` (`__init__.py`, `cli.py` with argparse, `__main__.py`) so `uv run anki-decks --help` and `uv run python -m anki_decks --help` print usage and exit 0
- [x] 2.2 Make bare `uv run anki-decks` exit 0 without network/dictionary/Anki work; verify exit code is 0
- [x] 2.3 Add `tests/test_cli.py` covering `--help` and bare invocation success; verify with `uv run pytest`
- [x] 2.4 Verify CLI chunk: `uv run ruff check`, `uv run ruff format --check`, `uv run ty check`, `uv run pytest`

## 3. Docs and env cleanup

- [x] 3.1 Rewrite `.env.example` without lingua/Postgres/Deepseek; keep a thin template (e.g. optional `GH_TOKEN`) so `ensure-env.sh` can copy it; verify file has no `POSTGRES_*` / `DEEPSEEK_*` / `lingua` product stack and still documents creating `.env`
- [x] 3.2 Replace `README.md` with a short description plus `uv sync`, CLI, and check commands; verify the documented commands match what works after tasks 1–2
- [x] 3.3 Docs/env verify: skip ruff/ty/pytest (non-code); spot-check README commands and `.env.example` contents manually

## 4. Integration check

- [x] 4.1 Final verify from a clean sync mindset: `uv sync`, `uv run anki-decks --help`, `uv run ruff check`, `uv run ruff format --check`, `uv run ty check`, `uv run pytest` — all succeed

## Workflow follow-up

- Archive the change after implementation is reviewed and merged (or when the project is ready to sync specs).
- Do not treat fixing `.devcontainer/post-create.sh` / missing `scripts/quality/` as part of this change unless it blocks local apply.
