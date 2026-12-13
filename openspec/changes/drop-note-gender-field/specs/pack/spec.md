# Spec Delta: pack

## MODIFIED Requirements

### Requirement: Pack reads notes artifacts without mutating them

`pack build` MUST read an existing notes directory containing `notes.csv` (required columns `lemma,pos,gloss_ru,example_en,example_ru,forms,cefr`) and `note_type.json` (JSON object whose keys are exactly `name`, `fields`, `front`, `back`), and MUST NOT modify those inputs. Missing required files or columns MUST fail the build. Extra CSV columns beyond the required set MAY be ignored. The output directory MUST NOT resolve to the same path as the notes directory.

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

The packer MUST build a single Anki notetype whose `name`, field names (in order), front template, and back template equal the values in `note_type.json`. The notetype MUST use a fixed project notetype id and fixed field/template ids so rebuilds update rather than duplicate. `note_type.json` `name` MUST equal `anki_decks_en_ru_v2`, `fields` MUST equal the seven notes field names in order, and `front`/`back` MUST equal the notes module template constants, or the build MUST fail.

#### Scenario: Packed notetype matches note_type.json

- **WHEN** a successful pack is read back
- **THEN** the package contains a notetype named `anki_decks_en_ru_v2` whose field names and front/back templates match `note_type.json`

#### Scenario: Zero-notes pack still includes notetype

- **WHEN** a successful pack has zero retained notes
- **THEN** the package still contains notetype `anki_decks_en_ru_v2`
