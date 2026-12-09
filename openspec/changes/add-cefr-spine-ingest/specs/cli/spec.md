# Spec Delta: cli

## ADDED Requirements

### Requirement: Spine build subcommand

The CLI SHALL expose a `spine build` subcommand that runs CEFR spine ingest per the `spine` capability and exits 0 on success. The `build` action SHALL accept `--cache-dir` (default `data/cache/spine`), `--output-dir` (default `data/spine`), and `--offline` (default false: allow download on cache miss or mismatch).

#### Scenario: Help lists spine build

- **WHEN** the user runs `anki-decks --help` or `anki-decks spine --help`
- **THEN** usage text mentions the `spine` command group and the `build` action

#### Scenario: Spine build success exit

- **WHEN** the user runs `anki-decks spine build` with valid cached or fixture-equivalent sources and a writable output directory
- **THEN** the process exits with status code 0 after writing spine artifacts

#### Scenario: Spine build failure exit

- **WHEN** `anki-decks spine build` fails checksum verification, fetch, or cannot read required sources
- **THEN** the process exits with a non-zero status code

#### Scenario: Offline empty cache fails

- **WHEN** the user runs `anki-decks spine build --offline` and a required pin file is missing from the cache directory
- **THEN** the process exits with a non-zero status code

#### Scenario: Path flags override defaults

- **WHEN** the user runs `anki-decks spine build --cache-dir /tmp/spine-cache --output-dir /tmp/spine-out` with valid sources in that cache
- **THEN** artifacts are written under `/tmp/spine-out` and sources are read from `/tmp/spine-cache`

#### Scenario: Missing spine action fails

- **WHEN** the user runs `anki-decks spine` with no subcommand
- **THEN** the process exits with a non-zero status code

## MODIFIED Requirements

### Requirement: Default invocation is non-failing scaffold

With no arguments, invoking the CLI MUST exit with status code 0 and MUST NOT require network access, dictionary inputs, or Anki packaging. Availability of subcommands such as `spine build` MUST NOT change this bare-invocation success behavior.

#### Scenario: Bare invocation

- **WHEN** the user runs `anki-decks` with no arguments
- **THEN** the process exits with status code 0 without performing dictionary export or spine ingest
