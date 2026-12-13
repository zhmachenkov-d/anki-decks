# Spec Delta: notes

## MODIFIED Requirements

### Requirement: Note fields and empty placeholders

Each note MUST expose exactly these fields in this order: `lemma`, `pos`, `gloss_ru`, `example_en`, `example_ru`, `forms`, `cefr`. The note field set MUST NOT include `gender`. The `forms` field MUST be populated from the enrichment forms layer when present (see forms collapse requirement) and MUST be the empty string when no forms exist for the lemma. The system MUST NOT place `match_kind`, `provenance`, or example attribution ids/usernames into note fields.

#### Scenario: Field order on successful notes.csv

- **WHEN** a successful notes build writes `notes.csv`
- **THEN** the header row is exactly `lemma,pos,gloss_ru,example_en,example_ru,forms,cefr`

#### Scenario: Forms and gender empty

- **WHEN** a successful notes build writes `notes.csv` and a retained lemma has no forms in the forms layer for any of its POS rows
- **THEN** that note’s `forms` value is an empty string


#### Scenario: Gender empty

- **WHEN** a successful notes build writes `notes.csv`
- **THEN** the header does not include `gender` and every data row has exactly the seven note fields with no `gender` cell

#### Scenario: Forms empty when morph missing

- **WHEN** a retained lemma has no forms in the forms layer for any of its POS rows
- **THEN** the note’s `forms` value is an empty string

### Requirement: Note type templates are defined without packing

The notes capability MUST define note type name `anki_decks_en_ru_v2` and HTML front/back templates as package constants suitable for a later packer. Front MUST be exactly `{{lemma}}`. Back MUST be exactly `{{pos}}<br>\n{{gloss_ru}}<br>\n{{forms}}<br>\n{{example_en}}<br>\n{{example_ru}}` (empty field values MAY render as blank). Template definition MUST NOT create an `.apkg` file. A successful build MUST write `note_type.json` whose JSON object has exactly keys `name`, `fields`, `front`, `back` with `name` equal to `anki_decks_en_ru_v2`, `fields` equal to the seven note field names in order, and `front`/`back` equal to those template strings.

#### Scenario: Templates exist as constants after package import

- **WHEN** the notes package is imported successfully
- **THEN** it exposes note type name `anki_decks_en_ru_v2` and front/back HTML template strings equal to the template strings above

### Requirement: Layered inputs stay read-only and notes artifacts are written

`notes build` MUST read an existing spine CSV with headers `lemma,pos,cefr,provenance` and an enrichment directory containing `gloss.csv` (headers `lemma,pos,gloss_ru,match_kind`), `examples.csv` (headers `lemma,pos,en_text,ru_text,en_id,ru_id,en_username,ru_username`), and `forms.csv` (headers `lemma,pos,forms`), and MUST NOT modify those inputs. A successful build MUST write UTF-8 `notes.csv`, `note_type.json`, and `manifest.json` via temp files then replace in that order (`notes.csv` → `note_type.json` → `manifest.json`). A crash between replaces MAY leave a mismatched set until the next success. Missing required inputs or columns MUST fail the build. The output directory MUST NOT resolve to the same path as the enrichment directory or the spine file’s parent directory. A successful build with zero retained notes MUST still write the three artifacts (possibly empty of note rows aside from the CSV header). The `manifest.json` MUST use `schema_version` `notes.v2` and MUST include exactly these keys: `schema_version`, `columns_notes` (the seven note field names in order), `spine_basename`, `enrich_basename`, `spine_row_count`, `gloss_row_count`, `example_row_count`, `forms_row_count` (equal to `len` of the forms map after load: non-empty lemma/pos/forms, first-wins dedupe), `note_count`, `multi_pos_note_count`, `dropped_no_gloss_count`, `note_type_name` (equal to `anki_decks_en_ru_v2`). After enrich→notes on the same enrich dir, notes `forms_row_count` MUST equal enrichment manifest `forms_row_count`.

#### Scenario: Successful build writes notes artifacts

- **WHEN** `notes build` completes successfully
- **THEN** the output directory contains `notes.csv`, `manifest.json` with `notes.v2` and the required counters/keys including `forms_row_count`, and `note_type.json` with name `anki_decks_en_ru_v2`

#### Scenario: Missing gloss.csv fails

- **WHEN** `notes build` is pointed at an enrich directory without `gloss.csv`
- **THEN** the process exits non-zero and does not publish a new successful notes artifact set

#### Scenario: Missing forms.csv fails

- **WHEN** `notes build` is pointed at an enrich directory without `forms.csv`
- **THEN** the process exits non-zero and does not publish a new successful notes artifact set

#### Scenario: Forms missing required columns fails

- **WHEN** `forms.csv` exists but lacks a required column among `lemma,pos,forms`
- **THEN** the process exits non-zero with a `SchemaError` whose message starts with `forms missing required column(s):`

#### Scenario: Spine bytes unchanged

- **WHEN** `notes build` completes successfully
- **THEN** the spine CSV bytes are unchanged from before the command ran

#### Scenario: Output dir colliding with enrich dir fails

- **WHEN** `--output-dir` resolves to the same directory as `--enrich-dir`
- **THEN** the process exits non-zero without replacing notes artifacts
