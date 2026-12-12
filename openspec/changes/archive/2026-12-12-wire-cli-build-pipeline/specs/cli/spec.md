# Spec Delta: cli

## ADDED Requirements

### Requirement: Top-level build pipeline command

The CLI SHALL expose a top-level `build` command (not nested under a stage group) that runs spine → enrich → notes → pack in that order using each stage’s default paths: spine cache `data/cache/spine` and output `data/spine`; enrich spine `data/spine/spine.csv`, cache `data/cache/enrichment`, output `data/enrich`; notes spine `data/spine/spine.csv`, enrich-dir `data/enrich`, output `data/notes`; pack notes-dir `data/notes`, output `data/pack`. The command SHALL accept `--offline` (default false; when true, pass offline to spine and enrich) and `--notice` (default `NOTICE`; pass to pack). Before running any stage, if the notice path is not an existing regular file (`Path.is_file()` is false), the command MUST exit with status code 1 and write one stderr line starting with `error:` without running stages. The command MUST NOT expose stage path override flags. On success it MUST exit 0 after writing at least: `data/spine/spine.csv`, `data/enrich/gloss.csv`, `data/notes/notes.csv`, `data/pack/deck.apkg`, `data/pack/NOTICE`, and `data/pack/manifest.json` (relative to the process cwd). On the first stage failure it MUST exit with status code 1, write one stderr line starting with `error:`, and MUST NOT continue later stages. If `build_pack` is never entered or does not complete successfully, an existing `data/pack/deck.apkg` MUST keep its prior bytes (pack writes via temp+replace only on success). Existing stage groups `spine` / `enrich` / `notes` / `pack` and their `build` actions MUST remain available with unchanged flags. When `--offline` is false, fetch-on-cache-miss behavior MUST match composing the stage commands with the same defaults (automated tests MUST cover only `--offline`).

#### Scenario: Root help lists top-level build

- **WHEN** the user runs `anki-decks --help`
- **THEN** usage text lists `build` among the top-level commands

#### Scenario: Help lists top-level build flags

- **WHEN** the user runs `anki-decks build --help`
- **THEN** usage text mentions `--offline` and `--notice`
- **AND** usage text does not mention `--cache-dir`, `--spine`, `--enrich-dir`, or `--notes-dir`

#### Scenario: Pipeline offline success exit

- **WHEN** the user runs `anki-decks build --offline` with warm spine cache files, a warm FreeDict file under `data/cache/enrichment`, a notice path where `Path.is_file()` is true, and writable default output directories
- **THEN** the process exits with status code 0
- **AND** `data/spine/spine.csv`, `data/enrich/gloss.csv`, `data/notes/notes.csv`, `data/pack/deck.apkg`, `data/pack/NOTICE`, and `data/pack/manifest.json` exist under the process cwd

#### Scenario: Offline empty spine cache fails without updating pack

- **WHEN** the user runs `anki-decks build --offline` and a required spine pin file is missing from `data/cache/spine`, and `data/pack/deck.apkg` already exists with known prior bytes
- **THEN** the process exits with status code 1 and writes one stderr line starting with `error:`
- **AND** `data/pack/deck.apkg` bytes are unchanged

#### Scenario: Offline empty FreeDict cache fails mid-pipeline

- **WHEN** the user runs `anki-decks build --offline` with a warm spine cache sufficient for spine success, but the FreeDict pin file is missing from `data/cache/enrichment`, and `data/pack/deck.apkg` already exists with known prior bytes
- **THEN** the process exits with status code 1 and writes one stderr line starting with `error:`
- **AND** `data/pack/deck.apkg` bytes are unchanged

#### Scenario: Missing notice fails before stages

- **WHEN** the user runs `anki-decks build --offline --notice missing-notice.txt` and `Path("missing-notice.txt").is_file()` is false
- **THEN** the process exits with status code 1 and writes one stderr line starting with `error:`
- **AND** no new `data/spine/spine.csv` is written by this invocation

#### Scenario: Notice flag override

- **WHEN** the user runs `anki-decks build --offline --notice ALT_NOTICE` with otherwise valid offline inputs for a successful pipeline and `Path("ALT_NOTICE").is_file()` is true
- **THEN** pack copies NOTICE bytes from `ALT_NOTICE` into `data/pack/NOTICE`

#### Scenario: Stage commands remain

- **WHEN** the user runs `anki-decks spine --help`, `anki-decks enrich --help`, `anki-decks notes --help`, or `anki-decks pack --help`
- **THEN** each stage group still exposes its `build` action as before this change

## MODIFIED Requirements

### Requirement: Default invocation is non-failing scaffold

With no arguments, invoking the CLI MUST exit with status code 0 and MUST NOT require network access, dictionary inputs, or Anki packaging. Availability of subcommands such as `build`, `spine build`, `enrich build`, `notes build`, or `pack build` MUST NOT change this bare-invocation success behavior.

#### Scenario: Bare invocation

- **WHEN** the user runs `anki-decks` with no arguments
- **THEN** the process exits with status code 0 without performing dictionary export, spine ingest, enrichment, notes mapping, packing, or the top-level build pipeline
