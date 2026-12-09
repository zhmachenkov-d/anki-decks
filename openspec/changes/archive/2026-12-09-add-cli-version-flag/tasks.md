# Implementation Tasks

## 1. CLI `--version` flag

- [x] 1.1 Replace `src/anki_decks/cli.py` with the exact file body from `design.md` Step 1 (`%(prog)s {__version__}`, no `-V`) — verify: `uv run python -c "from anki_decks.cli import build_parser; build_parser().parse_args(['--version'])"` exits via SystemExit 0
- [x] 1.2 Append `test_version_exits_zero` to `tests/test_cli.py` as in `design.md` Step 2 (assert `f"anki-decks {__version__}"`) — verify: `uv run pytest tests/test_cli.py::test_version_exits_zero -q` passes
- [x] 1.3 Run full verify suite — verify: `uv run ruff check && uv run ruff format --check && uv run ty check && uv run pytest` all succeed

## 2. Integration Verification

- [x] 2.1 Confirm console entry still routes to the same `main` — verify: `uv run anki-decks --version` prints `anki-decks` + current `__version__` and exits 0
- [x] 2.2 Confirm module entry parity — verify: `uv run python -m anki_decks --version` matches the same stdout/exit behavior

## Workflow follow-up

- After apply: `openspec archive add-cli-version-flag` (merge delta into living `cli` spec)
