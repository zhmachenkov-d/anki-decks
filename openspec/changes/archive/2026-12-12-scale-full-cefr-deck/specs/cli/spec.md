# Spec Delta: cli

## ADDED Requirements

### Requirement: QA report subcommand

The CLI SHALL expose a `qa report` subcommand that runs coverage reporting per the `qa` capability and exits 0 on success. The `report` action SHALL accept `--spine` (default `data/spine/spine.csv`), `--notes-dir` (default `data/notes`), and `--output-dir` (default `data/qa`). The command MUST NOT require network access. On failure it MUST exit with status code 1 and write one stderr line starting with `error:`.

#### Scenario: Help lists qa group

- **WHEN** the user runs `anki-decks --help`
- **THEN** usage text mentions the `qa` command group

#### Scenario: Help lists report action

- **WHEN** the user runs `anki-decks qa --help`
- **THEN** usage text mentions the `report` action

#### Scenario: Report help lists path flags

- **WHEN** the user runs `anki-decks qa report --help`
- **THEN** usage text mentions `--spine`, `--notes-dir`, and `--output-dir`

#### Scenario: QA report success exit

- **WHEN** the user runs `anki-decks qa report` with a valid spine CSV, a valid notes directory, and a writable output directory
- **THEN** the process exits with status code 0 after writing `coverage.json`

#### Scenario: QA report failure exit

- **WHEN** `anki-decks qa report` fails spine or notes read/schema validation
- **THEN** the process exits with status code 1 and writes one stderr line starting with `error:`

#### Scenario: Path flags override defaults

- **WHEN** the user runs `anki-decks qa report --spine /tmp/spine.csv --notes-dir /tmp/notes --output-dir /tmp/qa-out` with valid inputs
- **THEN** `coverage.json` is written under `/tmp/qa-out`, notes are read from `/tmp/notes`, and spine rows are read from `/tmp/spine.csv`

#### Scenario: Missing qa action fails

- **WHEN** the user runs `anki-decks qa` with no subcommand
- **THEN** the process exits with a non-zero status code

## MODIFIED Requirements

### Requirement: Default invocation is non-failing scaffold

With no arguments, invoking the CLI MUST exit with status code 0 and MUST NOT require network access, dictionary inputs, or Anki packaging. Availability of subcommands such as `build`, `qa report`, `spine build`, `enrich build`, `notes build`, or `pack build` MUST NOT change this bare-invocation success behavior.

#### Scenario: Bare invocation

- **WHEN** the user runs `anki-decks` with no arguments
- **THEN** the process exits with status code 0 without performing dictionary export, spine ingest, enrichment, notes mapping, packing, the top-level build pipeline, or a coverage report
