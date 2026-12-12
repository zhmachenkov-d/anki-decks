# Spec Delta: enrichment

## Purpose

Defines deterministic enrichment of a CEFR spine CSV with FreeDict RU glosses, Tatoeba EN–RU examples, and optional inflectional forms from a pinned kaikki-derived morph extract, producing separable layered artifacts and NOTICE—without Anki packing.

## ADDED Requirements

### Requirement: Morph extract pin supplies inflectional forms

The system SHALL include a fourth enrichment pin `morph_forms`: a UTF-8 comma-CSV filtered extract (stdlib `csv` dialect) derived from Wiktionary via kaikki (not a raw kaikki dump), filename `morph-en-forms.csv`, header exactly `lemma,pos,forms`. The pin MUST record id, filename, sha256, license, and attribution; its URL MUST be the empty string. On cache miss with a valid package bundle, the system MUST copy the bundled file into the enrichment cache (no network) even when `--offline` is set. When the cache file is missing and the bundle is missing or its SHA-256 mismatches the pin, `enrich build` MUST exit non-zero without publishing a new successful artifact set. LexiDeck, Oxford lists, raw kaikki dumps, and package-bundled pilot Tatoeba pair seeds MUST NOT be enrichment sources.

#### Scenario: Pin configuration includes morph_forms

- **WHEN** the enrichment pin configuration is loaded
- **THEN** it includes distinct entries for FreeDict, Tatoeba sentences_detailed, Tatoeba links, and morph_forms, and morph_forms has an empty URL and filename `morph-en-forms.csv`

#### Scenario: Offline morph cache miss copies bundled extract

- **WHEN** the user runs `anki-decks enrich build --offline` and the morph pin file is missing from the cache but the package bundle is present with matching sha256
- **THEN** the build copies the bundled file into the cache and proceeds without network

#### Scenario: Offline morph miss with missing bundle fails

- **WHEN** the user runs `anki-decks enrich build --offline` and the morph pin is missing from the cache and the package bundle is absent
- **THEN** the process exits non-zero without downloading and without replacing enrichment artifacts

#### Scenario: Morph checksum mismatch fails the build

- **WHEN** the morph pin’s cached or bundled bytes SHA-256 does not match the pin
- **THEN** `enrich build` exits non-zero and does not publish a new successful enrichment artifact set

### Requirement: Forms join onto gloss-retained identities

For each gloss-retained spine identity `(lemma, pos)`, the system MAY attach at most one forms string from the morph extract. Morph CSV MUST use header `lemma,pos,forms` and stdlib `csv` reading/writing (UTF-8, `lineterminator="\n"`, default excel dialect quoting). Matching MUST lowercase lemma identity and try exact spine `pos` first. If no POS hit, lemma fallback MUST attach the sole morph row for that lemma only when the morph index contains exactly one POS for that lemma; if two or more morph POS exist for the lemma and none match the spine pos, MUST NOT attach forms for that identity. The forms cell MUST be non-empty after strip to retain a forms row. Missing morph MUST NOT drop the gloss row. Morph rows for lemmas absent from gloss MUST NOT appear in `forms.csv`.

#### Scenario: POS match attaches forms

- **WHEN** a gloss-retained row `go,verb` matches a morph row with the same lemma and pos and non-empty forms
- **THEN** `forms.csv` contains exactly one row for that identity with that forms string

#### Scenario: Single-POS lemma fallback when spine POS differs

- **WHEN** a gloss-retained row is `go,verb` and morph has exactly one row for `go` with pos `noun` and non-empty forms
- **THEN** `forms.csv` contains one row for identity `go,verb` using that morph forms string

#### Scenario: Multi-POS morph without spine POS match skips forms

- **WHEN** a gloss-retained row is `access,verb` and morph has rows for `access` as `noun` and `adjective` only
- **THEN** that identity does not appear in `forms.csv` and remains in `gloss.csv`

#### Scenario: No morph still keeps gloss row

- **WHEN** a gloss-retained lemma has no morph row
- **THEN** the identity remains in `gloss.csv` and does not appear in `forms.csv`

## MODIFIED Requirements

### Requirement: Enrichment pins cover FreeDict gloss and Tatoeba pairs

The system SHALL use exactly four enrichment pins: FreeDict eng-rus, Tatoeba `sentences_detailed` export archive, Tatoeba `links` export archive, and `morph_forms` (kaikki-derived filtered comma-CSV). Each pin MUST record id, filename, sha256, license, and attribution. FreeDict and Tatoeba dump pins MUST record HTTPS URLs on allowlisted hosts (`download.freedict.org`, `downloads.tatoeba.org` under `/exports/`). The morph pin URL MUST be empty (package-bundled). LexiDeck, Oxford lists, raw kaikki dumps, and package-bundled pilot Tatoeba pair seeds MUST NOT be enrichment sources.

#### Scenario: Pin configuration names both sources

- **WHEN** the enrichment pin configuration is loaded
- **THEN** it includes distinct entries for FreeDict, Tatoeba sentences_detailed, Tatoeba links, and morph_forms, each with filename, sha256, license, and attribution fields

#### Scenario: Unresolved FreeDict checksum mismatch fails the build

- **WHEN** FreeDict source bytes’ SHA-256 does not match the pin after cache resolution rules (offline mismatch, or online re-fetch that still mismatches)
- **THEN** `enrich build` exits non-zero and does not publish a new successful enrichment artifact set

#### Scenario: Unresolved Tatoeba dump checksum mismatch fails the build

- **WHEN** a Tatoeba dump pin’s cached bytes SHA-256 does not match the pin after cache resolution rules
- **THEN** `enrich build` exits non-zero and does not publish a new successful enrichment artifact set

### Requirement: Hybrid FreeDict cache with offline tests

The system SHALL resolve FreeDict and Tatoeba dump pin bytes from a local cache directory when present and valid, and MAY download into that cache on miss or checksum mismatch when network use is allowed. Downloads MUST use HTTPS to allowlisted hosts only (`download.freedict.org` and `downloads.tatoeba.org`), MUST NOT follow HTTP redirects, MUST enforce a maximum response size of 512 MiB (`MAX_DOWNLOAD_BYTES`), MUST use a download socket timeout of 600 seconds for all pin downloads (including FreeDict), and MUST reject pin filenames that are not a single path basename. The morph pin MUST resolve via cache hit or package-bundle copy (never HTTP), with bundle copy attempted before treating an offline cache miss as fatal. Automated enrichment tests MUST use in-repo fixtures and MUST NOT require network access. Tests MUST cover the offline morph cache-miss → bundle-copy path (not only a pre-seeded cache).

#### Scenario: FreeDict cache hit skips download

- **WHEN** `enrich build` runs and the FreeDict pin file exists in the cache with a matching checksum
- **THEN** the build proceeds without performing a network fetch for FreeDict

#### Scenario: Offline FreeDict miss fails without download

- **WHEN** the user runs `anki-decks enrich build --offline` and the FreeDict pin file is missing from the cache
- **THEN** the process exits non-zero without downloading

#### Scenario: Offline Tatoeba dump miss fails without download

- **WHEN** the user runs `anki-decks enrich build --offline` and a required Tatoeba dump pin file is missing from the cache
- **THEN** the process exits non-zero without downloading

#### Scenario: Fixture-based enrichment tests stay offline

- **WHEN** enrichment unit or integration tests run in CI or local pytest
- **THEN** they complete using fixture inputs without opening network connections for source retrieval

### Requirement: Layered enrichment artifacts and manifest

A successful `enrich build` MUST write UTF-8 `gloss.csv` (header `lemma,pos,gloss_ru,match_kind`), `examples.csv` (header `lemma,pos,en_text,ru_text,en_id,ru_id,en_username,ru_username`), `forms.csv` (header `lemma,pos,forms`), and `manifest.json` via temp files then replace in that order (`gloss.csv` → `examples.csv` → `forms.csv` → `manifest.json` → `NOTICE`). `forms.csv` MUST be written even when zero form rows match (header only). Manifest MUST use `enrichment.v1` and MUST include pin metadata for all four pins, `spine_basename`, `spine_row_count`, `gloss_row_count`, `gloss_match_pos`, `gloss_match_lemma_fallback`, `example_row_count`, `forms_row_count`, `forms_match_pos`, `forms_match_lemma_fallback`, `pairs_source=tatoeba_exports`, `columns_gloss`, `columns_examples`, and `columns_forms`. `forms_row_count` MUST equal the number of data rows written to `forms.csv`. `forms_match_pos` / `forms_match_lemma_fallback` MUST count attached rows by match kind. A crash between replaces MAY leave a mismatched set until the next success. No Anki packages or merged spine.

#### Scenario: Successful build writes layered artifacts

- **WHEN** `enrich build` completes successfully
- **THEN** the output directory contains `gloss.csv`, `examples.csv`, `forms.csv`, and `manifest.json` consistent with the retained enrichment rows

#### Scenario: Zero form matches still writes forms.csv header

- **WHEN** `enrich build` completes successfully and no gloss-retained identity receives forms
- **THEN** `forms.csv` exists with header `lemma,pos,forms` and no data rows, and `forms_row_count` is 0

#### Scenario: Manifest records coverage counters

- **WHEN** a successful manifest is written after enriching a spine with both POS and lemma-fallback gloss hits, some examples, and some forms (POS and single-POS lemma fallback)
- **THEN** the manifest includes `enrichment.v1`, gloss counts by match kind, example row count, `forms_row_count`, `forms_match_pos`, `forms_match_lemma_fallback`, input spine row count, and `pairs_source=tatoeba_exports`

#### Scenario: Failed build before replace leaves prior artifacts

- **WHEN** `enrich build` fails during cache resolution or join (before final replaces)
- **THEN** existing enrichment output artifacts are left unchanged

### Requirement: NOTICE draft documents enrichment license layers

The repository-root `NOTICE` MUST declare v1 non-commercial intent, FreeDict CC BY-SA obligations, Tatoeba example provenance under CC BY 2.0 FR with per-sentence author attribution, kaikki/Wiktionary-derived morph forms under CC BY-SA (with GFDL upstream note), and spine-versus-enrichment separability. A successful `enrich build` MUST write the same NOTICE text into the enrichment output directory (identical bytes to the repo-root `NOTICE`). The enrichment package `NOTICE_TEXT` constant MUST match the repo-root `NOTICE` bytes.

#### Scenario: NOTICE draft exists after implementation

- **WHEN** the enrichment change implementation is complete
- **THEN** a `NOTICE` file at the repository root documents NC intent and enrichment license layers including Tatoeba CC BY 2.0 FR example provenance and Wiktionary/kaikki morph forms CC BY-SA

#### Scenario: NOTICE co-shipped with enrichment output

- **WHEN** `enrich build` completes successfully
- **THEN** the enrichment output directory contains a `NOTICE` file with identical bytes to the repository-root `NOTICE`
