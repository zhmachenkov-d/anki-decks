# Spec Delta: enrichment

## Purpose

Defines deterministic enrichment of a CEFR spine CSV with required Russian glosses from pinned FreeDict eng-rus data and optional EN–RU example pairs from a pilot pairs table that uses Tatoeba-export column schema (bundled seed in this change; full Tatoeba derive later), producing separable layered artifacts, match/coverage manifests, and a NOTICE draft—without morphology, Anki notes, or full-corpus polish.

## ADDED Requirements

### Requirement: Enrichment pins cover FreeDict gloss and Tatoeba pairs

The system SHALL use exactly two enrichment pins: FreeDict eng-rus and a pilot EN–RU pairs table (Tatoeba column schema; bundled seed bytes in this change). Each pin MUST record id, filename, sha256, license, and attribution. FreeDict MUST include an HTTPS allowlisted URL. The pairs pin MUST be satisfiable from package-bundled pilot bytes without network fetch. LexiDeck, Oxford lists, and kaikki dumps MUST NOT be enrichment sources here.

#### Scenario: Pin configuration names both sources

- **WHEN** the enrichment pin configuration is loaded
- **THEN** it includes distinct entries for FreeDict and Tatoeba pairs, each with filename, sha256, license, and attribution fields

#### Scenario: Unresolved FreeDict checksum mismatch fails the build

- **WHEN** FreeDict source bytes’ SHA-256 does not match the pin after cache resolution rules (offline mismatch, or online re-fetch that still mismatches)
- **THEN** `enrich build` exits non-zero and does not publish a new successful enrichment artifact set

### Requirement: Hybrid FreeDict cache with offline tests

The system SHALL resolve FreeDict pin bytes from a local cache directory when present and valid, and MAY download into that cache on miss or checksum mismatch when network use is allowed. FreeDict downloads MUST use HTTPS to allowlisted hosts only, MUST NOT follow HTTP redirects, MUST enforce a maximum response size, and MUST reject pin filenames that are not a single path basename. Automated enrichment tests MUST use in-repo fixtures and MUST NOT require network access.

#### Scenario: FreeDict cache hit skips download

- **WHEN** `enrich build` runs and the FreeDict pin file exists in the cache with a matching checksum
- **THEN** the build proceeds without performing a network fetch for FreeDict

#### Scenario: Offline FreeDict miss fails without download

- **WHEN** the user runs `anki-decks enrich build --offline` and the FreeDict pin file is missing from the cache
- **THEN** the process exits non-zero without downloading

#### Scenario: Fixture-based enrichment tests stay offline

- **WHEN** enrichment unit or integration tests run in CI or local pytest
- **THEN** they complete using fixture inputs without opening network connections for source retrieval

### Requirement: Spine input is read-only

`enrich build` MUST read an existing spine CSV with header `lemma,pos,cefr,provenance` and MUST NOT modify, replace, or delete that spine file or its directory artifacts. Missing spine file or missing required spine columns MUST fail the build.

#### Scenario: Successful enrich leaves spine untouched

- **WHEN** `enrich build` completes successfully against a spine CSV
- **THEN** the spine CSV bytes are unchanged from before the command ran

#### Scenario: Missing spine file fails

- **WHEN** `enrich build` is pointed at a non-existent spine path
- **THEN** the process exits non-zero and writes no successful enrichment artifact set

### Requirement: Gloss join requires RU gloss with POS-then-lemma matching

The system SHALL keep a spine row in enrichment only when FreeDict yields a non-empty RU quote. Matching MUST use the spine lemma lowercased for identity, try `(lemma, aliased_pos)` first, then fall back to the first FreeDict entry for that lemma (including when spine POS has no alias). The gloss MUST be the first RU quote of the chosen entry. Each retained row MUST record match kind `pos` or `lemma_fallback`. Output `lemma` values MUST be lowercased.

#### Scenario: POS alias match selects verb gloss

- **WHEN** a spine row `abandon,verb,...` matches a FreeDict entry with orth `abandon` and FreeDict POS `v` via the alias map
- **THEN** the gloss layer includes that row with the first RU quote from that verb entry and match kind `pos`

#### Scenario: Lemma fallback when POS does not align

- **WHEN** a spine row’s lemma exists in FreeDict but no entry matches after POS alias mapping
- **THEN** the gloss layer includes the row using the first FreeDict entry for that lemma and match kind `lemma_fallback`

#### Scenario: Missing gloss drops the spine row from enrichment

- **WHEN** a spine lemma has no FreeDict RU quote
- **THEN** that spine identity does not appear in `gloss.csv` or `examples.csv`

### Requirement: Optional example attach with token and length filters

For each gloss-retained spine identity, the system MAY attach at most one EN–RU example pair from the pairs table. A candidate pair MUST have non-empty EN and RU text after strip, MUST contain the spine lemma as a whole token in the EN text after `str.lower`, and MUST have EN text length `len(en)` in the inclusive band 3..120 (Unicode code points). Among candidates that pass, the system MUST pick the first pair in file order. Failure to attach an example MUST NOT remove the gloss row.

#### Scenario: Matching example is attached

- **WHEN** a gloss-retained lemma has a pairs-table row whose EN text contains the lemma as a whole token within the length band and RU text is non-empty
- **THEN** `examples.csv` contains exactly one row for that spine identity with that EN/RU pair

#### Scenario: No example still keeps gloss row

- **WHEN** a gloss-retained lemma has no pairs-table candidate passing filters
- **THEN** the identity remains in `gloss.csv` and does not appear in `examples.csv`

#### Scenario: At most one example per identity

- **WHEN** multiple pairs-table rows pass filters for the same gloss-retained identity
- **THEN** only the first passing row in file order is written to `examples.csv`

### Requirement: Layered enrichment artifacts and manifest

A successful `enrich build` MUST write UTF-8 `gloss.csv` (header `lemma,pos,gloss_ru,match_kind`), `examples.csv` (header `lemma,pos,en_text,ru_text,en_id,ru_id,en_username,ru_username`), and `manifest.json` via temp files then replace in that order. Manifest MUST use `enrichment.v1` and MUST include pin metadata, `spine_basename`, `spine_row_count`, `gloss_row_count`, `gloss_match_pos`, `gloss_match_lemma_fallback`, `example_row_count`, `pairs_source=pilot_schema_seed`, `columns_gloss`, and `columns_examples`. A crash between replaces MAY leave a mismatched set until the next success. No Anki packages, forms stores, or merged spine.

#### Scenario: Successful build writes layered artifacts

- **WHEN** `enrich build` completes successfully
- **THEN** the output directory contains `gloss.csv`, `examples.csv`, and `manifest.json` consistent with the retained enrichment rows

#### Scenario: Manifest records coverage counters

- **WHEN** a successful manifest is written after enriching a spine with both POS and lemma-fallback gloss hits and some examples
- **THEN** the manifest includes `enrichment.v1`, gloss counts by match kind, example row count, input spine row count, and `pairs_source=pilot_schema_seed`

#### Scenario: Failed build before replace leaves prior artifacts

- **WHEN** `enrich build` fails during cache resolution or join (before final replaces)
- **THEN** existing enrichment output artifacts are left unchanged

### Requirement: NOTICE draft documents enrichment license layers

The change MUST add a repo-root `NOTICE` draft declaring v1 non-commercial intent, FreeDict CC BY-SA obligations, pilot pairs schema notes, and spine-versus-enrichment separability. A successful `enrich build` MUST write the same NOTICE text into the enrichment output directory (identical bytes to the repo-root `NOTICE`).

#### Scenario: NOTICE draft exists after implementation

- **WHEN** the enrichment change implementation is complete
- **THEN** a `NOTICE` file at the repository root documents NC intent and enrichment license layers

#### Scenario: NOTICE co-shipped with enrichment output

- **WHEN** `enrich build` completes successfully
- **THEN** the enrichment output directory contains a `NOTICE` file with identical bytes to the repository-root `NOTICE`
