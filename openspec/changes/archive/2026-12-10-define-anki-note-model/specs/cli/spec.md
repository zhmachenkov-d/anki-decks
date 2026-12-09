# Spec Delta: cli

## ADDED Requirements

### Requirement: Notes build subcommand

The CLI SHALL expose a `notes build` subcommand that runs note mapping per the `notes` capability and exits 0 on success. The `build` action SHALL accept `--spine` (default `data/spine/spine.csv`), `--enrich-dir` (default `data/enrich`), and `--output-dir` (default `data/notes`). The command MUST NOT require network access.

#### Scenario: Help lists notes build

- **WHEN** the user runs `anki-decks --help` or `anki-decks notes --help`
- **THEN** usage text mentions the `notes` command group and the `build` action

#### Scenario: Notes build success exit

- **WHEN** the user runs `anki-decks notes build` with a valid spine CSV, a valid enrichment directory, and a writable output directory
- **THEN** the process exits with status code 0 after writing notes artifacts

#### Scenario: Notes build failure exit

- **WHEN** `anki-decks notes build` fails spine or enrichment read/schema validation
- **THEN** the process exits with status code 1 and writes one stderr line starting with `error:`

#### Scenario: Path flags override defaults

- **WHEN** the user runs `anki-decks notes build --spine /tmp/spine.csv --enrich-dir /tmp/enrich --output-dir /tmp/notes-out` with valid inputs
- **THEN** notes artifacts are written under `/tmp/notes-out`, enrichment layers are read from `/tmp/enrich`, and spine rows are read from `/tmp/spine.csv`

#### Scenario: Missing notes action fails

- **WHEN** the user runs `anki-decks notes` with no subcommand
- **THEN** the process exits with a non-zero status code

## MODIFIED Requirements

### Requirement: Default invocation is non-failing scaffold

With no arguments, invoking the CLI MUST exit with status code 0 and MUST NOT require network access, dictionary inputs, or Anki packaging. Availability of subcommands such as `spine build`, `enrich build`, or `notes build` MUST NOT change this bare-invocation success behavior.

#### Scenario: Bare invocation

- **WHEN** the user runs `anki-decks` with no arguments
- **THEN** the process exits with status code 0 without performing dictionary export, spine ingest, enrichment, or notes mapping
