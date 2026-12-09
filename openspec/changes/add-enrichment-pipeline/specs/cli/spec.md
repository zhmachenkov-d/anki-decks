# Spec Delta: cli

## ADDED Requirements

### Requirement: Enrich build subcommand

The CLI SHALL expose an `enrich build` subcommand that runs enrichment per the `enrichment` capability and exits 0 on success. The `build` action SHALL accept `--spine` (default `data/spine/spine.csv`), `--cache-dir` (default `data/cache/enrichment`), `--output-dir` (default `data/enrich`), and `--offline` (default false: allow FreeDict download on cache miss or mismatch).

#### Scenario: Help lists enrich build

- **WHEN** the user runs `anki-decks --help` or `anki-decks enrich --help`
- **THEN** usage text mentions the `enrich` command group and the `build` action

#### Scenario: Enrich build success exit

- **WHEN** the user runs `anki-decks enrich build` with a valid spine CSV, valid cached or fixture-equivalent enrichment sources, and a writable output directory
- **THEN** the process exits with status code 0 after writing enrichment artifacts

#### Scenario: Enrich build failure exit

- **WHEN** `anki-decks enrich build` fails checksum verification, fetch, spine read, or cannot resolve required sources
- **THEN** the process exits with status code 1 and writes one stderr line starting with `error:` that names the failing pin or spine path when applicable

#### Scenario: Offline empty FreeDict cache fails

- **WHEN** the user runs `anki-decks enrich build --offline` and the FreeDict pin file is missing from the cache directory
- **THEN** the process exits with a non-zero status code

#### Scenario: Path flags override defaults

- **WHEN** the user runs `anki-decks enrich build --spine /tmp/spine.csv --cache-dir /tmp/enrich-cache --output-dir /tmp/enrich-out` with valid inputs
- **THEN** enrichment artifacts are written under `/tmp/enrich-out`, FreeDict/pairs are resolved from `/tmp/enrich-cache`, and spine rows are read from `/tmp/spine.csv`

#### Scenario: Missing enrich action fails

- **WHEN** the user runs `anki-decks enrich` with no subcommand
- **THEN** the process exits with a non-zero status code

## MODIFIED Requirements

### Requirement: Default invocation is non-failing scaffold

With no arguments, invoking the CLI MUST exit with status code 0 and MUST NOT require network access, dictionary inputs, or Anki packaging. Availability of subcommands such as `spine build` or `enrich build` MUST NOT change this bare-invocation success behavior.

#### Scenario: Bare invocation

- **WHEN** the user runs `anki-decks` with no arguments
- **THEN** the process exits with status code 0 without performing dictionary export, spine ingest, or enrichment
