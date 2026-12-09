# Spec Delta: cli

## ADDED Requirements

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
