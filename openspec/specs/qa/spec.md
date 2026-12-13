# qa Specification

## Purpose

Defines a read-only coverage report over existing spine and notes artifacts so operators can publish per-CEFR and gap statistics for a full A1–C2 deck build without changing enrichment sources or note semantics.

## Requirements

### Requirement: Coverage report inputs and outputs

`qa report` MUST read an existing spine CSV (required columns `lemma,pos,cefr,provenance,lexicore_rank,lexicore_total_count`) and an existing notes directory containing `notes.csv` whose header field names MUST equal exactly the notes field set `lemma,pos,gloss_ru,example_en,example_ru,forms,cefr` in that order (no missing columns, no extra columns such as `gender`). It MUST write a single file `coverage.json` under the output directory via a temporary file then atomic replace. It MUST NOT modify spine or notes inputs. Missing required files or columns, or extra notes columns, MUST fail the report. The report MUST NOT require network access and MUST NOT invent gloss or example text.

#### Scenario: Success writes coverage.json

- **WHEN** the operator runs `qa report` with a valid spine CSV, a valid notes directory, and a writable output directory
- **THEN** the process exits with status code 0 after writing `coverage.json` under the output directory
- **AND** the spine CSV and notes directory contents are unchanged

#### Scenario: Missing notes.csv fails

- **WHEN** the notes directory exists but does not contain `notes.csv`
- **THEN** the report fails with a non-zero exit and one stderr line starting with `error:`

#### Scenario: Missing spine file fails

- **WHEN** the spine path is not an existing regular file
- **THEN** the report fails with a non-zero exit and one stderr line starting with `error:`

#### Scenario: Missing required columns fails

- **WHEN** the spine CSV or notes.csv is missing a required column
- **THEN** the report fails with a non-zero exit and one stderr line starting with `error:`

#### Scenario: Missing lexicore_rank column fails

- **WHEN** the spine CSV lacks `lexicore_rank`
- **THEN** the report fails with a non-zero exit and one stderr line starting with `error:`

#### Scenario: Extra gender column on notes fails

- **WHEN** notes.csv includes a `gender` column in addition to the seven required note fields
- **THEN** the report fails with a non-zero exit and one stderr line starting with `error:`

#### Scenario: Wrong notes column order fails

- **WHEN** notes.csv has exactly the seven required note field names but not in the required order
- **THEN** the report fails with a non-zero exit and one stderr line starting with `error:`

### Requirement: Coverage metrics schema

A successful report MUST write UTF-8 JSON to `coverage.json` with `schema_version` equal to `qa.v3`, serialized with two-space indent, object keys sorted, and a trailing newline. It MUST include integer fields `spine_row_count`, `spine_lemma_count`, `note_count`, `lemmas_missing_notes`, `notes_missing_examples`, `notes_empty_forms`, `spine_lexicore_hit_lemmas`, `spine_lexicore_miss_lemmas`, and object `notes_by_cefr` with keys exactly `A1`,`A2`,`B1`,`B2`,`C1`,`C2` (integer values). It MUST NOT include `notes_empty_gender`. Successful reports MUST satisfy `spine_lexicore_hit_lemmas + spine_lexicore_miss_lemmas == spine_lemma_count`.

#### Scenario: Schema and counters match fixture

- **WHEN** a successful report completes over the project qa fixtures with known gap counts
- **THEN** `coverage.json` bytes equal the checked-in expected fixture JSON
- **AND** `schema_version` is `qa.v3`

#### Scenario: Offline / no network

- **WHEN** the operator runs `qa report` with local spine and notes artifacts
- **THEN** the report completes without opening network connections

### Requirement: Gap definitions

`spine_row_count` MUST equal the number of spine data rows retained by the qa spine loader (non-empty `lemma` and `pos`, valid CEFR band A1…C2). `spine_lemma_count` MUST equal the number of distinct lowercased lemmas among those rows. `note_count` MUST equal the number of notes.csv data rows with non-empty `lemma` after strip; each such row increments counts even if lemmas duplicate. `lemmas_missing_notes` MUST equal `|spine_lemmas − note_lemmas|` where both sets use lowercased lemmas from retained spine rows and retained notes rows. A retained note increments `notes_missing_examples` when both `example_en` and `example_ru` are empty after strip. `notes_empty_forms` MUST count retained notes whose `forms` is empty after strip (morph miss or no forms layer match). The report MUST NOT define or emit a `notes_empty_gender` counter. `spine_lexicore_hit_lemmas` MUST equal the number of distinct lowercased spine lemmas that have at least one retained spine row whose `lexicore_rank` is non-empty after strip. `spine_lexicore_miss_lemmas` MUST equal the number of distinct lowercased spine lemmas for which every retained spine row has empty `lexicore_rank` after strip (includes lemmas outside LexiCore’s A1–C1 list such as many C2 rows). Missing `lexicore_rank` or `lexicore_total_count` on spine.csv MUST fail the report. `notes_by_cefr` MUST count retained notes by their `cefr` field. Invalid CEFR on a retained spine or notes row MUST fail the report.

#### Scenario: Lemma missing from notes

- **WHEN** the spine contains retained rows for lemma `gamma` and notes.csv has no retained row for `gamma`
- **THEN** `lemmas_missing_notes` equals 1 in the fixture report

#### Scenario: Empty examples counted

- **WHEN** a retained notes.csv row has empty `example_en` and empty `example_ru`
- **THEN** that note increments `notes_missing_examples`

#### Scenario: Invalid note cefr fails

- **WHEN** a notes.csv data row has a non-empty lemma and a `cefr` value outside A1…C2
- **THEN** the report fails with a non-zero exit and one stderr line starting with `error:`

#### Scenario: Invalid spine cefr fails

- **WHEN** a spine data row has non-empty lemma and pos and a `cefr` value outside A1…C2
- **THEN** the report fails with a non-zero exit and one stderr line starting with `error:`

#### Scenario: LexiCore miss lemmas counted

- **WHEN** retained spine rows include lemma `gamma` with empty `lexicore_rank` and no other row for that lemma has a non-empty rank
- **THEN** `spine_lexicore_miss_lemmas` equals 1 in the fixture report
