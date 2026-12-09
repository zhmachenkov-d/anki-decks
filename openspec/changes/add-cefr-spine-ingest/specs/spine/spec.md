# Spec Delta: spine

## Purpose

Defines deterministic ingest of the pinned CEFR-J and Octanove vocabulary CSVs into a local spine inventory (lemma, POS, CEFR, provenance) with checksum verification, collision rules, and versioned CSV plus manifest outputs—without enrichment or Anki packaging.

## ADDED Requirements

### Requirement: Spine pins are raw OLP CSVs with checksums

The system SHALL treat the CEFR-J Vocabulary Profile 1.5 CSV and the Octanove Vocabulary Profile C1/C2 1.0 CSV as the sole spine source pins for ingest. Each pin MUST record a commit-pinned HTTPS retrieval URL on `raw.githubusercontent.com`, an expected SHA-256 digest, a license string, and an attribution string. The system MUST NOT use LexiCore-5000 or a third-party merged wordlist as a spine membership source in this capability.

#### Scenario: Pin manifest names both sources

- **WHEN** the spine pin configuration is loaded
- **THEN** it includes distinct entries for CEFR-J and Octanove, each with url, sha256, license, and attribution fields

#### Scenario: Unresolved checksum mismatch fails the build

- **WHEN** a source file’s SHA-256 does not match the pin after the cache resolution rules (offline mismatch, or online re-fetch that still mismatches)
- **THEN** `spine build` exits non-zero and does not publish a new successful `spine.csv` + `manifest.json` pair

### Requirement: Hybrid cache with offline tests

The system SHALL resolve source bytes from a local cache directory when present and valid, and MAY download into that cache on miss or on checksum mismatch when network use is allowed. Downloads MUST use HTTPS to allowlisted hosts only, MUST NOT follow HTTP redirects, MUST enforce a maximum response size, and MUST reject pin filenames that are not a single path basename. Automated tests MUST exercise ingest using in-repo fixture slices and MUST NOT require network access.

#### Scenario: Cache hit skips download

- **WHEN** `spine build` runs and both pinned files exist in the cache with matching checksums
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

The system SHALL emit one spine row per retained headword×POS with columns `lemma`, `pos`, `cefr`, and `provenance`. The `lemma` value MUST be the source headword lowercased for identity; `pos` and `cefr` MUST preserve the source strings (after stripping surrounding whitespace). `provenance` MUST be `cefrj` for rows taken from CEFR-J and `octanove` for rows taken from Octanove. Rows with empty headword, empty pos, or empty CEFR after strip MUST be skipped. If a required column header is missing from a source CSV, the build MUST fail. CEFR-J rows MUST use bands in `{A1,A2,B1,B2}` only; Octanove rows MUST use bands in `{C1,C2}` only; other bands MUST fail the build. A successful build MUST retain at least one row with `cefr=C2` and `provenance=octanove`.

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

### Requirement: Versioned spine.csv and manifest.json outputs

`spine build` MUST write `spine.csv` and `manifest.json` to the configured output directory by fully writing temporary files first, then replacing the finals. `spine.csv` MUST use header `lemma,pos,cefr,provenance` and UTF-8 encoding. `manifest.json` MUST include at least: schema version string `spine.v1`, `columns` equal to `["lemma","pos","cefr","provenance"]`, per-pin url, sha256, filename, license, and attribution, output row count, and counts of in-file and cross-source collisions dropped. A crash between the two final replaces MAY leave a mismatched pair until the next successful build.

#### Scenario: Successful build writes both artifacts

- **WHEN** `spine build` completes successfully against valid sources
- **THEN** the output directory contains `spine.csv` and `manifest.json` consistent with the retained row set

#### Scenario: Manifest records schema version, columns, and license fields

- **WHEN** a successful manifest is written
- **THEN** it contains schema version `spine.v1`, `columns` `["lemma","pos","cefr","provenance"]`, and each pin entry includes license and attribution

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
