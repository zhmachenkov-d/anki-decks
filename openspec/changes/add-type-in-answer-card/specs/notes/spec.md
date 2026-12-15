# Spec Delta: notes

## MODIFIED Requirements

### Requirement: Note type templates are defined without packing

The notes capability MUST define note type name `anki_decks_en_ru_v3` and two named HTML card templates as package constants suitable for a later packer. The seven note field names in order MUST be exactly `lemma`, `pos`, `gloss_ru`, `example_en`, `example_ru`, `forms`, `cefr`. Template `Recognition` front MUST be exactly `{{lemma}}` and back MUST be exactly `{{pos}}<br>\n{{gloss_ru}}<br>\n{{forms}}<br>\n{{example_en}}<br>\n{{example_ru}}`. Template `Production` front MUST be exactly `{{pos}}<br>\n{{gloss_ru}}<br>\n{{type:lemma}}` and back MUST be exactly `{{FrontSide}}\n<hr id=answer>\n{{lemma}}<br>\n{{forms}}<br>\n{{example_en}}<br>\n{{example_ru}}` (empty field values MAY render as blank). Template definition MUST NOT create an `.apkg` file. A successful build MUST write `note_type.json` whose JSON object has exactly keys `name`, `fields`, `templates` with `name` equal to `anki_decks_en_ru_v3`, `fields` equal to the seven note field names in order above, and `templates` equal to a JSON array of exactly two objects in order—each object having exactly keys `name`, `front`, `back`—matching `Recognition` then `Production` with the front/back strings above.

#### Scenario: Templates exist as constants after package import

- **WHEN** the notes package is imported successfully
- **THEN** it exposes note type name `anki_decks_en_ru_v3` and Recognition/Production front/back HTML template strings equal to the template strings above

#### Scenario: note_type.json carries both templates

- **WHEN** a successful notes build writes `note_type.json`
- **THEN** the file has keys exactly `name`, `fields`, `templates`, name `anki_decks_en_ru_v3`, `fields` equal to `[lemma, pos, gloss_ru, example_en, example_ru, forms, cefr]`, and `templates` lists Recognition then Production with the locked front/back strings

### Requirement: Layered inputs stay read-only and notes artifacts are written

`notes build` MUST read an existing spine CSV with headers `lemma,pos,cefr,provenance` and an enrichment directory containing `gloss.csv` (headers `lemma,pos,gloss_ru,match_kind`), `examples.csv` (headers `lemma,pos,en_text,ru_text,en_id,ru_id,en_username,ru_username`), and `forms.csv` (headers `lemma,pos,forms`), and MUST NOT modify those inputs. A successful build MUST write UTF-8 `notes.csv`, `note_type.json`, and `manifest.json` via temp files then replace in that order (`notes.csv` → `note_type.json` → `manifest.json`). A crash between replaces MAY leave a mismatched set until the next success. Missing required inputs or columns MUST fail the build. The output directory MUST NOT resolve to the same path as the enrichment directory or the spine file’s parent directory. A successful build with zero retained notes MUST still write the three artifacts (possibly empty of note rows aside from the CSV header). The `manifest.json` MUST use `schema_version` `notes.v2` and MUST include exactly these keys: `schema_version`, `columns_notes` (exactly `lemma`, `pos`, `gloss_ru`, `example_en`, `example_ru`, `forms`, `cefr` in that order), `spine_basename`, `enrich_basename`, `spine_row_count`, `gloss_row_count`, `example_row_count`, `forms_row_count` (equal to `len` of the forms map after load: non-empty lemma/pos/forms, first-wins dedupe), `note_count`, `multi_pos_note_count`, `dropped_no_gloss_count`, `note_type_name` (equal to `anki_decks_en_ru_v3`). After enrich→notes on the same enrich dir, notes `forms_row_count` MUST equal enrichment manifest `forms_row_count`.

#### Scenario: Successful build writes notes artifacts

- **WHEN** `notes build` completes successfully
- **THEN** the output directory contains `notes.csv`, `manifest.json` with `notes.v2` and the required counters/keys including `forms_row_count`, and `note_type.json` with name `anki_decks_en_ru_v3`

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
