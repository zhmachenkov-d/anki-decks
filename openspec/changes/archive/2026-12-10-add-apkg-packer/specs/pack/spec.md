# Spec Delta: pack

## Purpose

Defines deterministic packing of lemma-only notes artifacts into a hierarchical CEFR Anki `.apkg`, with stable note guids and fixed notetype identity for rebuilds, CEFR subdeck routing, a NOTICE sidecar beside the package, and a versioned pack manifest—without end-to-end pipeline orchestration or audio.

## ADDED Requirements

### Requirement: Pack reads notes artifacts without mutating them

`pack build` MUST read an existing notes directory containing `notes.csv` (required columns `lemma,pos,gloss_ru,example_en,example_ru,forms,cefr,gender`) and `note_type.json` (JSON object whose keys are exactly `name`, `fields`, `front`, `back`), and MUST NOT modify those inputs. Missing required files or columns MUST fail the build. Extra CSV columns beyond the required set MAY be ignored. The output directory MUST NOT resolve to the same path as the notes directory.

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

The packer MUST build a single Anki notetype whose `name`, field names (in order), front template, and back template equal the values in `note_type.json`. The notetype MUST use a fixed project notetype id and fixed field/template ids so rebuilds update rather than duplicate. `note_type.json` `name` MUST equal `anki_decks_en_ru_v1`, `fields` MUST equal the eight notes field names in order, and `front`/`back` MUST equal the notes module template constants, or the build MUST fail.

#### Scenario: Packed notetype matches note_type.json

- **WHEN** a successful pack is read back
- **THEN** the package contains a notetype named `anki_decks_en_ru_v1` whose field names and front/back templates match `note_type.json`

#### Scenario: Zero-notes pack still includes notetype

- **WHEN** a successful pack has zero retained notes
- **THEN** the package still contains notetype `anki_decks_en_ru_v1`

### Requirement: Hierarchical English CEFR deck with all bands in package file

The written `.apkg` MUST contain one root deck named exactly `English CEFR` and subdecks named exactly `English CEFR::A1`, `English CEFR::A2`, `English CEFR::B1`, `English CEFR::B2`, `English CEFR::C1`, and `English CEFR::C2`. All seven deck rows MUST be present in the package file even when some bands have zero notes. Deck identity for rebuild/import is by these names. Anki desktop import MAY omit empty decks from the user’s collection; this Phase 4 contract is package-file presence (verified by reading the `.apkg`), not post-import UI. Full redistributable product hierarchy with every band non-empty is a later full-corpus concern.

#### Scenario: All CEFR subdecks present in package file

- **WHEN** a successful pack is read back from the `.apkg`
- **THEN** deck names include `English CEFR` and all six `English CEFR::<band>` names for bands A1 through C2

### Requirement: Notes route by cefr with stable guids

Each `notes.csv` data row with a non-empty `lemma` after strip MUST become exactly one Anki note in the subdeck `English CEFR::<cefr>` where `<cefr>` is that row’s `cefr` value. Rows with empty `lemma` after strip MUST be skipped. Lemma identity for guid and duplicate detection MUST use the lowercased stripped lemma. Duplicate lemmas MUST fail the build. The `cefr` value MUST be one of A1, A2, B1, B2, C1, C2 or the build MUST fail. Note guid MUST be derived deterministically from the fixed notetype id and the lowercased lemma. Field values MUST be written in `note_type.json` field order from the CSV columns of the same names (lemma field stores the lowercased form). A successful pack with zero retained notes MUST still write `.apkg` (hierarchy only), NOTICE, and manifest. Reimport updates matched notes by guid; moving cards across CEFR subdecks when `cefr` changes is NOT required.

#### Scenario: Note lands in matching CEFR subdeck

- **WHEN** `notes.csv` contains a row with `lemma=hello` and `cefr=A1`
- **THEN** the packed note for `hello` belongs to deck `English CEFR::A1`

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
