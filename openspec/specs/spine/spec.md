# spine Specification

## Purpose

Defines deterministic ingest of the pinned CEFR-J and Octanove vocabulary CSVs into a local spine inventory (lemma, POS, CEFR, provenance) with checksum verification, collision rules, and versioned CSV plus manifest outputs—without enrichment or Anki packaging.

## Requirements

### Requirement: Spine pins are raw OLP CSVs with checksums

The system SHALL treat exactly three spine source pins for ingest: the CEFR-J Vocabulary Profile 1.5 CSV, the Octanove Vocabulary Profile C1/C2 1.0 CSV, and LexiCore-5000 CSV, with pin ids exactly `cefrj`, `octanove`, and `lexicore`. Each pin MUST record a commit-pinned HTTPS retrieval URL on `raw.githubusercontent.com`, an expected SHA-256 digest, a license string, and an attribution string. CEFR-J and Octanove remain the sole membership sources. LexiCore-5000 MUST NOT be used as a spine membership source. The LexiCore pin MUST use filename `LexiCore_5000.csv`, license `CC BY 4.0`, and MUST be required for a successful build. A pin set that is not exactly those three ids MUST fail with a `SchemaError` before artifact replace.

#### Scenario: Pin manifest names both sources

- **WHEN** the spine pin configuration is loaded
- **THEN** it includes distinct entries for CEFR-J, Octanove, and LexiCore, each with url, sha256, license, and attribution fields

#### Scenario: Unresolved checksum mismatch fails the build

- **WHEN** a source file’s SHA-256 does not match the pin after the cache resolution rules (offline mismatch, or online re-fetch that still mismatches)
- **THEN** `spine build` exits non-zero and does not publish a new successful `spine.csv` + `manifest.json` pair

#### Scenario: Offline LexiCore miss fails the build

- **WHEN** `spine build --offline` runs and the LexiCore pin file is missing from the cache
- **THEN** the build exits non-zero without downloading and without publishing a new successful artifact pair

### Requirement: Hybrid cache with offline tests

The system SHALL resolve source bytes from a local cache directory when present and valid, and MAY download into that cache on miss or on checksum mismatch when network use is allowed. Downloads MUST use HTTPS to allowlisted hosts only, MUST NOT follow HTTP redirects, MUST enforce a maximum response size, and MUST reject pin filenames that are not a single path basename. Automated tests MUST exercise ingest using in-repo fixture slices and MUST NOT require network access. LexiCore pin bytes follow the same cache rules as CEFR-J and Octanove.

#### Scenario: Cache hit skips download

- **WHEN** `spine build` runs and all pinned files exist in the cache with matching checksums
- **THEN** the build proceeds without performing a network fetch

#### Scenario: Online mismatch triggers re-fetch then verify

- **WHEN** `spine build` runs without `--offline` and a cached file’s SHA-256 does not match the pin
- **THEN** the system re-downloads that pin, verifies the digest, and only then replaces the cache file; if the downloaded bytes still mismatch, the build fails with a checksum error

#### Scenario: Offline mismatch fails without re-fetch

- **WHEN** `spine build --offline` runs and a cached file’s SHA-256 does not match the pin
- **THEN** the build exits non-zero without downloading

#### Scenario: Fixture-based tests stay offline

- **WHEN** the spine unit or integration tests run in CI or local pytest
- **THEN** they complete using fixture inputs without opening network connections for source retrieval

#### Scenario: Non-allowlisted URL is rejected

- **WHEN** a pin URL is not HTTPS on an allowlisted host
- **THEN** `spine build` exits non-zero without writing a successful artifact pair

### Requirement: Normalized spine row model

The system SHALL emit one spine row per retained headword×POS with columns `lemma`, `pos`, `cefr`, `provenance`, `lexicore_rank`, and `lexicore_total_count`. The `lemma` value MUST be the source headword lowercased for identity; `pos` and `cefr` MUST preserve the source strings (after stripping surrounding whitespace). `provenance` MUST be `cefrj` for rows taken from CEFR-J and `octanove` for rows taken from Octanove. Overlay columns MUST follow the LexiCore overlay left-join requirement. Rows with empty headword, empty pos, or empty CEFR after strip MUST be skipped. If a required column header is missing from a CEFR-J or Octanove source CSV, the build MUST fail. CEFR-J rows MUST use bands in `{A1,A2,B1,B2}` only; Octanove rows MUST use bands in `{C1,C2}` only; other bands MUST fail the build. A successful build MUST retain at least one row with `cefr=C2` and `provenance=octanove`.

#### Scenario: CEFR-J row maps to provenance cefrj

- **WHEN** a CEFR-J CSV row with headword `Abandon`, pos `verb`, CEFR `B1` is normalized and retained
- **THEN** the spine row is `lemma=abandon`, `pos=verb`, `cefr=B1`, `provenance=cefrj`

#### Scenario: Octanove-only row maps to provenance octanove

- **WHEN** an Octanove CSV row whose lemma×pos is not already retained from CEFR-J is normalized
- **THEN** the spine row uses `provenance=octanove` and the Octanove CEFR band

#### Scenario: Empty CEFR cell is skipped

- **WHEN** a source row has non-empty headword and pos but CEFR is blank after strip
- **THEN** that row does not appear in `spine.csv`

#### Scenario: Missing required column fails the build

- **WHEN** a source CSV lacks a required `headword`, `pos`, or `CEFR` header
- **THEN** `spine build` exits non-zero

#### Scenario: Disallowed band for provenance fails the build

- **WHEN** a CEFR-J row carries CEFR `C1` or an Octanove row carries CEFR `B2`
- **THEN** `spine build` exits non-zero

#### Scenario: Missing C2 octanove row fails the build

- **WHEN** merge completes with no retained `C2` row from Octanove
- **THEN** `spine build` exits non-zero

### Requirement: Collision identity and precedence

Spine identity MUST be the pair `(lemma, pos)` after lemma lowercasing. When the same identity appears more than once within a single source file, the system MUST keep the first row and drop later duplicates. When the same identity appears in both CEFR-J and Octanove, the system MUST keep the CEFR-J row and MUST NOT replace it with the Octanove row (earlier teaching band wins on overlaps; Octanove still contributes C1/C2-only identities).

#### Scenario: In-file duplicate keeps first (Octanove)

- **WHEN** Octanove contains two consecutive rows with the same headword and pos but different notes
- **THEN** only the first row contributes a spine entry for that identity

#### Scenario: In-file duplicate keeps first (CEFR-J)

- **WHEN** CEFR-J contains two rows with the same headword and pos
- **THEN** only the first row contributes a spine entry for that identity

#### Scenario: Cross-source duplicate prefers CEFR-J

- **WHEN** CEFR-J has identity `(anchor, noun)` at B2 and Octanove has the same identity at C1
- **THEN** the spine contains a single row for that identity with `cefr` and `provenance` from CEFR-J

### Requirement: LexiCore overlay left-joins rank and frequency by lemma

After CEFR-J/Octanove merge, `spine build` MUST left-join the required LexiCore pin onto each retained spine row by lowercased lemma equal to LexiCore `word`. On hit, MUST set `lexicore_rank` to the decimal digit string of LexiCore `rank_global` and `lexicore_total_count` to the decimal digit string of LexiCore `total_count` (characters only from `0`–`9`, no sign, no separators). On miss, both overlay cells MUST be the empty string. The join MUST NOT drop any spine row, MUST NOT overwrite `lemma`, `pos`, `cefr`, or `provenance`, and MUST NOT copy LexiCore `pos` or `cefr_level` into spine fields. Duplicate LexiCore `word` rows MUST keep the first row in file order. The LexiCore CSV MUST include headers `rank_global`, `word`, and `total_count`; missing any of those headers MUST fail with a `SchemaError` before artifact replace. If a LexiCore data row has non-empty `word` but `rank_global` or `total_count` is empty after strip or is not a `0`–`9` digit string, `spine build` MUST exit non-zero with a `SchemaError` before artifact replace.

#### Scenario: Lemma hit fills overlay columns

- **WHEN** a retained spine row has lemma `the` and LexiCore contains `word=the` with `rank_global=2` and `total_count=691175993`
- **THEN** that spine row’s `lexicore_rank` is `2` and `lexicore_total_count` is `691175993`

#### Scenario: Lemma miss leaves overlay empty

- **WHEN** a retained spine row’s lemma is absent from LexiCore
- **THEN** that row remains in `spine.csv` with empty `lexicore_rank` and `lexicore_total_count`

#### Scenario: Multi-POS lemma shares the same overlay

- **WHEN** spine retains `access` as noun and verb and LexiCore has one row for `word=access`
- **THEN** both spine rows receive the same `lexicore_rank` and `lexicore_total_count`

#### Scenario: C2-only row is never dropped for LexiCore miss

- **WHEN** a retained C2 Octanove-only lemma is absent from LexiCore
- **THEN** the row remains in `spine.csv` with empty overlay columns

#### Scenario: Partial LexiCore row fails the build

- **WHEN** a LexiCore data row has non-empty `word` and empty `total_count` after strip
- **THEN** `spine build` exits non-zero without publishing a new successful artifact pair

#### Scenario: Missing LexiCore required columns fails the build

- **WHEN** the LexiCore CSV lacks a `total_count` header
- **THEN** `spine build` exits non-zero without publishing a new successful artifact pair

### Requirement: Versioned spine.csv and manifest.json outputs

`spine build` MUST write `spine.csv` and `manifest.json` to the configured output directory by fully writing temporary files first, then replacing the finals. `spine.csv` MUST use header `lemma,pos,cefr,provenance,lexicore_rank,lexicore_total_count` and UTF-8 encoding. `manifest.json` MUST include at least: schema version string `spine.v2`, `columns` equal to `["lemma","pos","cefr","provenance","lexicore_rank","lexicore_total_count"]`, per-pin url, sha256, filename, license, and attribution for all three pins, output row count, counts of in-file and cross-source collisions dropped, `lexicore_hit_row_count` (rows with non-empty `lexicore_rank` after strip), and `lexicore_miss_row_count` (rows with empty `lexicore_rank` after strip). Manifest hit/miss counters are row-level; QA lemma-level counters are separate. A crash between the two final replaces MAY leave a mismatched pair until the next successful build.

#### Scenario: Successful build writes both artifacts

- **WHEN** `spine build` completes successfully against valid sources
- **THEN** the output directory contains `spine.csv` and `manifest.json` consistent with the retained row set including overlay columns

#### Scenario: Manifest records schema version, columns, and license fields

- **WHEN** a successful manifest is written
- **THEN** it contains schema version `spine.v2`, `columns` `["lemma","pos","cefr","provenance","lexicore_rank","lexicore_total_count"]`, each of the three pin entries includes license and attribution, and LexiCore overlay hit/miss row counts are present

#### Scenario: Oversized download fails

- **WHEN** a download exceeds the maximum allowed response size
- **THEN** `spine build` exits non-zero without publishing a new successful artifact pair

#### Scenario: HTTP redirect is rejected

- **WHEN** a pin fetch would follow an HTTP redirect
- **THEN** `spine build` exits non-zero without following the redirect

#### Scenario: Failed build before replace leaves prior artifacts

- **WHEN** `spine build` fails during cache resolution or normalize (before final replaces)
- **THEN** existing `spine.csv` / `manifest.json` are left unchanged

### Requirement: Spine build does not emit Anki or enrichment artifacts

A successful spine build MUST NOT write Anki packages, note templates, RU glosses, inflection tables, or example sentence stores. A full project `NOTICE` file is out of scope for this capability; pin license and attribution in the manifest MUST still be recorded.

#### Scenario: Output directory contains only spine artifacts

- **WHEN** `spine build` succeeds
- **THEN** the configured output directory’s required deliverables are limited to `spine.csv` and `manifest.json` (plus any pre-existing unrelated files the command did not create)
