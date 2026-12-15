# pack Specification

## Purpose

Defines deterministic packing of lemma-only notes artifacts into a hierarchical CEFR Anki `.apkg`, with stable note guids and fixed notetype identity for rebuilds, CEFR subdeck routing, a NOTICE sidecar beside the package, and a versioned pack manifest—without end-to-end pipeline orchestration or audio.

## Requirements

### Requirement: Pack reads notes artifacts without mutating them

`pack build` MUST read an existing notes directory containing `notes.csv` (required columns `lemma,pos,gloss_ru,example_en,example_ru,forms,cefr`) and `note_type.json` (JSON object whose keys are exactly `name`, `fields`, `templates`), and MUST NOT modify those inputs. Missing required files or columns MUST fail the build. Extra CSV columns beyond the required set MAY be ignored. The output directory MUST NOT resolve to the same path as the notes directory.

#### Scenario: Successful pack leaves notes bytes unchanged

- **WHEN** `pack build` completes successfully
- **THEN** `notes.csv` and `note_type.json` bytes in the notes directory are unchanged from before the command ran

#### Scenario: Missing notes.csv fails

- **WHEN** `pack build` is pointed at a notes directory without `notes.csv`
- **THEN** the process exits non-zero and does not publish a new successful pack artifact set

#### Scenario: Output dir colliding with notes dir fails

- **WHEN** `--output-dir` resolves to the same directory as `--notes-dir`
- **THEN** the process exits non-zero without replacing pack artifacts

### Requirement: Note type is taken from note_type.json with fixed Anki id

The packer MUST build a single Anki notetype whose `name`, field names (in order), and card templates equal the values in `note_type.json`. The notetype MUST use fixed project ids: notetype id `1765324800003` (`NOTE_TYPE_ID = 1_765_324_800_003`), field ids unchanged from existing `FIELD_IDS` (`lemma`→1 … `cefr`→7), template ids `Recognition`→1 and `Production`→2, so **same-id** rebuilds update rather than duplicate. `note_type.json` `name` MUST equal `anki_decks_en_ru_v3`, `fields` MUST equal exactly `[lemma, pos, gloss_ru, example_en, example_ru, forms, cefr]`, and `templates` MUST be an array of exactly two objects in order—each object having exactly keys `name`, `front`, `back`—with names `Recognition` and `Production` whose `front`/`back` equal the notes module template constants for those cards, or the build MUST fail. Stale or hybrid `note_type.json` objects that use top-level `front` and/or `back` (with or without `templates`) MUST fail validation with a `SchemaError`. Note guids derived from notetype id `1765324800003` do not match guids from the prior v2 notetype id—importing v3 into a collection that still has `anki_decks_en_ru_v2` notes yields a second notetype and parallel notes, not an in-place update.

#### Scenario: Packed notetype matches note_type.json

- **WHEN** a successful pack is read back
- **THEN** the package contains a notetype named `anki_decks_en_ru_v3` with notetype id `1765324800003` whose field names and two card templates (Recognition then Production, template ids 1 and 2) match `note_type.json`

#### Scenario: Zero-notes pack still includes notetype

- **WHEN** a successful pack has zero retained notes
- **THEN** the package still contains notetype `anki_decks_en_ru_v3` with both Recognition and Production templates

#### Scenario: Legacy single-template note_type.json fails

- **WHEN** `note_type.json` has keys `name`, `fields`, `front`, `back` without `templates`
- **THEN** the process exits non-zero with a `SchemaError` and does not publish a new successful pack artifact set

### Requirement: Hierarchical English CEFR deck with all bands in package file

The written `.apkg` MUST contain one root deck named exactly `English CEFR` and subdecks named exactly `English CEFR::A1`, `English CEFR::A2`, `English CEFR::B1`, `English CEFR::B2`, `English CEFR::C1`, and `English CEFR::C2`. All seven deck rows MUST be present in the package file even when some bands have zero notes. Deck identity for rebuild/import is by these names. Anki desktop import MAY omit empty decks from the user’s collection; this Phase 4 contract is package-file presence (verified by reading the `.apkg`), not post-import UI. Full redistributable product hierarchy with every band non-empty is a later full-corpus concern.

#### Scenario: All CEFR subdecks present in package file

- **WHEN** a successful pack is read back from the `.apkg`
- **THEN** deck names include `English CEFR` and all six `English CEFR::<band>` names for bands A1 through C2

### Requirement: Notes route by cefr with stable guids

Each `notes.csv` data row with a non-empty `lemma` after strip MUST become exactly one Anki note in the subdeck `English CEFR::<cefr>` where `<cefr>` is that row’s `cefr` value. That note MUST yield exactly two cards (one per notetype template: Recognition and Production), both in the same CEFR subdeck—card fan-out equals the number of templates on the notetype (one `note(...)` call per retained row; do not invent separate deck branches). Rows with empty `lemma` after strip MUST be skipped. Lemma identity for guid and duplicate detection MUST use the lowercased stripped lemma. Duplicate lemmas MUST fail the build. The `cefr` value MUST be one of A1, A2, B1, B2, C1, C2 or the build MUST fail. Note guid MUST be derived deterministically from the fixed notetype id and the lowercased lemma. Field values MUST be written in `note_type.json` field order from the CSV columns of the same names (lemma field stores the lowercased form). A successful pack with zero retained notes MUST still write `.apkg` (hierarchy only), NOTICE, and manifest. Reimport updates matched notes by guid **when the notetype id is unchanged**; moving cards across CEFR subdecks when `cefr` changes is NOT required. The packer MUST NOT create separate Production/Recognition deck branches.

#### Scenario: Note lands in matching CEFR subdeck

- **WHEN** `notes.csv` contains a row with `lemma=hello` and `cefr=A1`
- **THEN** the packed note for `hello` has both Recognition and Production cards in deck `English CEFR::A1`

#### Scenario: Two sibling cards per retained note

- **WHEN** a successful pack retains N notes (N > 0)
- **THEN** the package contains exactly 2N cards and each retained note has exactly two cards

#### Scenario: Invalid cefr fails

- **WHEN** a notes row has non-empty lemma and `cefr` not in A1…C2
- **THEN** the process exits non-zero and does not publish a new successful pack artifact set

#### Scenario: Guid stable across rebuilds

- **WHEN** the same notes inputs are packed twice
- **THEN** the note guid for each lemma is identical across both `.apkg` files

#### Scenario: Duplicate lemma fails

- **WHEN** `notes.csv` contains two rows with the same lemma after strip and lowercasing
- **THEN** the process exits non-zero and does not publish a new successful pack artifact set

### Requirement: NOTICE sidecar accompanies the apkg

A successful pack MUST write `deck.apkg` and a `NOTICE` file into the output directory. The `NOTICE` bytes MUST be identical to the file at the configured notice path (CLI default `NOTICE`, cwd-relative like other path flags). The packer MUST NOT add NOTICE as Anki media inside the `.apkg`. Missing notice path MUST fail the build. Redistributable sharing MUST distribute the output directory contents (at least `deck.apkg` + `NOTICE`), not the `.apkg` alone.

#### Scenario: NOTICE co-shipped beside apkg

- **WHEN** `pack build` completes successfully
- **THEN** the output directory contains `deck.apkg` and `NOTICE` with bytes identical to the notice input file

#### Scenario: Missing NOTICE input fails

- **WHEN** the notice path file is absent
- **THEN** the process exits non-zero and does not publish a new successful pack artifact set

### Requirement: Pack artifacts are written with manifest

A successful build MUST write UTF-8 `manifest.json` and MUST publish `deck.apkg`, `NOTICE`, then `manifest.json` via temp files then replace in that order (`deck.apkg` → `NOTICE` → `manifest.json`). A crash between replaces MAY leave a mismatched set until the next success. The `manifest.json` MUST use `schema_version` `pack.v1` and MUST include exactly these keys: `schema_version`, `notes_basename` (final path component of the notes directory), `apkg_basename` (equal to `deck.apkg`), `root_deck_name` (equal to `English CEFR`), `note_type_name`, `note_count`, `notes_by_cefr` (object with keys A1…C2 and integer counts).

#### Scenario: Successful pack writes artifacts

- **WHEN** `pack build` completes successfully
- **THEN** the output directory contains `deck.apkg`, `NOTICE`, and `manifest.json` with `pack.v1` and the required keys
