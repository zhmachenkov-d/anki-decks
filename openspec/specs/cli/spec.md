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

With no subcommands or export work implemented yet, invoking the CLI with no arguments MUST exit with status code 0 and MUST NOT require network access, dictionary inputs, or Anki packaging.

#### Scenario: Bare invocation

- **WHEN** the user runs `anki-decks` with no arguments
- **THEN** the process exits with status code 0 without performing dictionary export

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
