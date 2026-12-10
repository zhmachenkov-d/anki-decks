# Spec Delta: cli

## ADDED Requirements

### Requirement: Pack build subcommand

The CLI SHALL expose a `pack build` subcommand that runs packing per the `pack` capability and exits 0 on success. The `build` action SHALL accept `--notes-dir` (default `data/notes`), `--output-dir` (default `data/pack`), and `--notice` (default `NOTICE`) as path arguments. The command MUST NOT require network access.

#### Scenario: Help lists pack build

- **WHEN** the user runs `anki-decks --help` or `anki-decks pack --help`
- **THEN** usage text mentions the `pack` command group and the `build` action

#### Scenario: Pack build success exit

- **WHEN** the user runs `anki-decks pack build` with a valid notes directory, a readable NOTICE file, and a writable output directory
- **THEN** the process exits with status code 0 after writing pack artifacts

#### Scenario: Pack build failure exit

- **WHEN** `anki-decks pack build` fails notes read/schema validation or missing NOTICE
- **THEN** the process exits with status code 1 and writes one stderr line starting with `error:`

#### Scenario: Path flags override defaults

- **WHEN** the user runs `anki-decks pack build --notes-dir /tmp/notes --output-dir /tmp/pack-out --notice /tmp/NOTICE` with valid inputs
- **THEN** pack artifacts are written under `/tmp/pack-out`, notes are read from `/tmp/notes`, and NOTICE bytes are taken from `/tmp/NOTICE`

#### Scenario: Missing pack action fails

- **WHEN** the user runs `anki-decks pack` with no subcommand
- **THEN** the process exits with a non-zero status code

## MODIFIED Requirements

### Requirement: Default invocation is non-failing scaffold

With no arguments, invoking the CLI MUST exit with status code 0 and MUST NOT require network access, dictionary inputs, or Anki packaging. Availability of subcommands such as `spine build`, `enrich build`, `notes build`, or `pack build` MUST NOT change this bare-invocation success behavior.

#### Scenario: Bare invocation

- **WHEN** the user runs `anki-decks` with no arguments
- **THEN** the process exits with status code 0 without performing dictionary export, spine ingest, enrichment, notes mapping, or packing
