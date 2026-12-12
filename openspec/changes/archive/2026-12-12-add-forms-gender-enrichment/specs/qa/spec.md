# Spec Delta: qa

## MODIFIED Requirements

### Requirement: Gap definitions

`spine_row_count` MUST equal the number of spine data rows retained by the shared spine loader (non-empty `lemma` and `pos`, valid CEFR band A1…C2). `spine_lemma_count` MUST equal the number of distinct lowercased lemmas among those rows. `note_count` MUST equal the number of notes.csv data rows with non-empty `lemma` after strip; each such row increments counts even if lemmas duplicate. `lemmas_missing_notes` MUST equal `|spine_lemmas − note_lemmas|` where both sets use lowercased lemmas from retained spine rows and retained notes rows. A retained note increments `notes_missing_examples` when both `example_en` and `example_ru` are empty after strip. `notes_empty_forms` MUST count retained notes whose `forms` is empty after strip (morph miss or no forms layer match). `notes_empty_gender` MUST count retained notes whose `gender` is empty after strip (`gender` remains empty by design in this release). `notes_by_cefr` MUST count retained notes by their `cefr` field. Invalid CEFR on a retained spine or notes row MUST fail the report.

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
