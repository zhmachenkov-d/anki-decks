# cli Specification

## Purpose

Defines the anki-decks command-line entrypoint: how users invoke the tool, how help is exposed, and the success exit behavior of the initial scaffold before dictionary export features exist.

## Requirements

### Requirement: CLI is invocable by project name

The system SHALL expose a console command named `anki-decks` and SHALL also be runnable as a Python module under the package name `anki_decks`.

#### Scenario: Console script is available after install

- **WHEN** the project is installed into the active environment via the project's package manager
- **THEN** invoking `anki-decks --help` succeeds and prints usage information

#### Scenario: Module invocation works

- **WHEN** the user runs `python -m anki_decks --help` in an environment where the package is installed
- **THEN** the process exits successfully and prints usage information

### Requirement: Help exits successfully

When the user requests help, the CLI MUST print usage text to standard output and MUST exit with status code 0.

#### Scenario: Help via long option

- **WHEN** the user runs `anki-decks --help`
- **THEN** usage text is written to stdout and the process exit code is 0

### Requirement: Default invocation is non-failing scaffold

With no arguments, invoking the CLI MUST exit with status code 0 and MUST NOT require network access, dictionary inputs, or Anki packaging. Availability of subcommands such as `spine build`, `enrich build`, `notes build`, or `pack build` MUST NOT change this bare-invocation success behavior.

#### Scenario: Bare invocation

- **WHEN** the user runs `anki-decks` with no arguments
- **THEN** the process exits with status code 0 without performing dictionary export, spine ingest, enrichment, notes mapping, or packing

### Requirement: Version flag reports package version

The CLI MUST accept `--version` for both the `anki-decks` console script and `python -m anki_decks`. It MUST write exactly one line to standard output of the form `anki-decks <version>`, where `<version>` is the package `__version__` string with no other stdout content, and MUST exit with status code 0. The CLI MUST NOT require network access or dictionary inputs to answer `--version`. Automatic argparse help exposure of `--version` is allowed; manual edits to the parser `description` are not required by this change.

#### Scenario: Version via long option

- **WHEN** the user runs `anki-decks --version`
- **THEN** stdout is exactly one line equal to `anki-decks ` concatenated with the current package `__version__`
- **AND** the process exit code is 0

#### Scenario: Version via module invocation

- **WHEN** the user runs `python -m anki_decks --version` in an environment where the package is installed
- **THEN** stdout is exactly one line equal to `anki-decks ` concatenated with the current package `__version__`
- **AND** the process exit code is 0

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
