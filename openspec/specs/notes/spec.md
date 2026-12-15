# notes Specification

## Purpose

Defines deterministic collapse of spine and enrichment layers into lemma-only Anki note records with a fixed seven-field set (no grammatical gender), derived CEFR, pedagogy-ordered POS, concatenated RU glosses, optional examples, optional forms, and versioned notes artifacts—without packing `.apkg`.

## Requirements

### Requirement: Note identity is one note per lemma

The system SHALL emit at most one note per distinct spine lemma (lowercased identity). Notes MUST NOT use lemma×POS as note identity. A lemma MUST be omitted from notes when none of its spine POS rows have a non-empty gloss in the gloss layer after strip. Notes MUST be emitted in first-seen lemma order as spine rows are read.

#### Scenario: Multi-POS lemma yields a single note

- **WHEN** spine contains `access` as noun and verb and both POS rows have glosses
- **THEN** exactly one note exists with `lemma=access`

#### Scenario: Lemma without any gloss is dropped

- **WHEN** a spine lemma has one or more POS rows but none appear in `gloss.csv` with a non-empty `gloss_ru` after strip
- **THEN** that lemma does not appear in the notes artifact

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

### Requirement: Derived CEFR is minimum band among glossed spine rows

For each retained lemma, `cefr` MUST be the minimum CEFR band among spine rows for that lemma that have a non-empty gloss after strip, using the total order A1 < A2 < B1 < B2 < C1 < C2. Spine rows lacking a gloss MUST NOT participate in the minimum. Every spine row’s `cefr` value MUST be a key in that total order or the build MUST fail.

#### Scenario: Min band across differing glossed POS levels

- **WHEN** lemma `access` has glossed spine rows noun/B1 and verb/B2
- **THEN** the note’s `cefr` is `B1`

#### Scenario: Unglossed lower band does not pull CEFR

- **WHEN** lemma `book` has spine rows noun/A2 (glossed) and verb/A1 (no gloss)
- **THEN** the note’s `cefr` is `A2`

### Requirement: POS list uses full labels and pedagogy order

The `pos` field MUST list every distinct spine POS for the lemma using the full spine POS string (not abbreviations), ordered by the pedagogy canon `noun`, `verb`, `adjective`, `adverb`, `pronoun`, `determiner`, `preposition`, `conjunction`, `number`, `particle`, `interjection`, `prefix`, `suffix`, then any other POS strings sorted alphabetically. Values MUST be joined with `, ` (comma + space). POS present on the spine but lacking a gloss MUST still appear in `pos`.

#### Scenario: Pedagogy order on multi-POS lemma

- **WHEN** a lemma has spine POS `verb` and `noun`
- **THEN** the note’s `pos` field is `noun, verb`

#### Scenario: Unglossed POS still listed

- **WHEN** lemma `book` has spine POS `noun` (glossed) and `verb` (no gloss)
- **THEN** the note’s `pos` field is `noun, verb` and `gloss_ru` contains only the noun segment

### Requirement: Gloss is pos-tagged concatenation

The `gloss_ru` field MUST concatenate one segment per glossed POS row as `{pos}: {gloss_ru}` using the same full POS string and the same pedagogy order among segments that have glosses, joined with `; ` (semicolon + space). POS rows without a gloss MUST NOT contribute a segment. Duplicate `(lemma, pos)` gloss keys MUST keep the first row in file order.

#### Scenario: Pos-tagged gloss concat

- **WHEN** lemma `access` has glosses noun→`доступ` and verb→`получать доступ`
- **THEN** `gloss_ru` is `noun: доступ; verb: получать доступ`

### Requirement: Forms field collapses like gloss segments

The `forms` field MUST concatenate one segment per POS that has a non-empty forms string in the forms layer as `{pos}: {forms}` using the full spine POS string and the same pedagogy order among segments that have forms, joined with `; ` (semicolon + space). POS rows without a forms entry MUST NOT contribute a segment. Duplicate `(lemma, pos)` forms keys MUST keep the first row in file order. Missing forms for all POS MUST yield an empty `forms` field and MUST NOT drop the note.

#### Scenario: Pos-tagged forms concat

- **WHEN** lemma `go` has forms verb→`goes, went, gone` and no noun forms
- **THEN** `forms` is `verb: goes, went, gone`

#### Scenario: Multi-POS forms concat in pedagogy order

- **WHEN** lemma `access` has forms noun→`accesses` and verb→`accessed, accessing`
- **THEN** `forms` is `noun: accesses; verb: accessed, accessing`

### Requirement: Example is first non-empty in spine order

Among spine rows for a retained lemma, in spine file order, the system MUST attach the first `(example_en, example_ru)` pair found in the examples layer for that `(lemma, pos)`. If no such pair exists, both example fields MUST be empty. Missing examples MUST NOT drop the note. Duplicate example keys MUST keep the first row in file order.

#### Scenario: First spine-order example wins

- **WHEN** a lemma’s earlier spine POS row has no example and a later spine POS row has an EN–RU example
- **THEN** the note uses that later pair for `example_en` and `example_ru`

#### Scenario: No example keeps the note

- **WHEN** a lemma has at least one gloss but no examples for any of its POS rows
- **THEN** the note is still written with empty `example_en` and `example_ru`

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
