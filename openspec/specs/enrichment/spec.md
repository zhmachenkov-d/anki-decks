# enrichment Specification

## Purpose

Defines deterministic enrichment of a CEFR spine CSV with required Russian glosses from pinned FreeDict eng-rus data and optional EN–RU example pairs from a pilot pairs table that uses Tatoeba-export column schema (bundled seed in this change; full Tatoeba derive later), producing separable layered artifacts, match/coverage manifests, and a NOTICE draft—without morphology, Anki notes, or full-corpus polish.

## Requirements

### Requirement: Enrichment pins cover FreeDict gloss and Tatoeba pairs

The system SHALL use exactly three enrichment pins: FreeDict eng-rus, Tatoeba `sentences_detailed` export archive, and Tatoeba `links` export archive. Each pin MUST record id, filename, sha256, license, attribution, and an HTTPS URL. FreeDict MUST use an allowlisted FreeDict host. Tatoeba dump pins MUST use HTTPS host `downloads.tatoeba.org` with paths under `/exports/`. Package-bundled pilot pair seeds, LexiDeck, Oxford lists, and kaikki dumps MUST NOT be enrichment sources.

#### Scenario: Pin configuration names both sources

- **WHEN** the enrichment pin configuration is loaded
- **THEN** it includes distinct entries for FreeDict, Tatoeba sentences_detailed, and Tatoeba links, each with filename, sha256, license, attribution, and HTTPS URL fields

#### Scenario: Unresolved FreeDict checksum mismatch fails the build

- **WHEN** FreeDict source bytes’ SHA-256 does not match the pin after cache resolution rules (offline mismatch, or online re-fetch that still mismatches)
- **THEN** `enrich build` exits non-zero and does not publish a new successful enrichment artifact set

#### Scenario: Unresolved Tatoeba dump checksum mismatch fails the build

- **WHEN** a Tatoeba dump pin’s cached bytes SHA-256 does not match the pin after cache resolution rules
- **THEN** `enrich build` exits non-zero and does not publish a new successful enrichment artifact set

### Requirement: Hybrid FreeDict cache with offline tests

The system SHALL resolve FreeDict and Tatoeba dump pin bytes from a local cache directory when present and valid, and MAY download into that cache on miss or checksum mismatch when network use is allowed. Downloads MUST use HTTPS to allowlisted hosts only (`download.freedict.org` and `downloads.tatoeba.org`), MUST NOT follow HTTP redirects, MUST enforce a maximum response size of 512 MiB (`MAX_DOWNLOAD_BYTES`), MUST use a download socket timeout of 600 seconds for all pin downloads (including FreeDict), and MUST reject pin filenames that are not a single path basename. Automated enrichment tests MUST use in-repo fixtures and MUST NOT require network access.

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

### Requirement: Tatoeba dump archives yield derived EN–RU pairs

On `enrich build`, after resolving the two Tatoeba dump pins from cache, the system MUST open each `.tar.bz2` with mode `r:bz2`, require exactly one member whose basename is `sentences_detailed.csv` or `links.csv` respectively (shared helper; missing → `SchemaError` `archive missing {name}`; duplicate → `archive has duplicate {name}`), read those members as UTF-8 (strict), derive EN–RU pairs only from `eng`/`rus` linked sentences (including usernames), keep only pairs whose ids are decimal digit strings, treat duplicate sentence ids as last-row-wins when indexing, and pass that derived list into example selection. Malformed individual CSV rows MUST be skipped without failing the build.

#### Scenario: Cached dumps derive pairs for examples

- **WHEN** `enrich build` runs offline with valid FreeDict and both Tatoeba dump archives cached
- **THEN** example attachment uses pairs derived from those dumps and the manifest records `pairs_source=tatoeba_exports`

#### Scenario: Missing dump member fails before replace

- **WHEN** a Tatoeba dump archive has zero members whose basename equals the required CSV name
- **THEN** loading that archive raises `SchemaError` with message `archive missing {exact_member_name}` (and during `enrich build` this occurs before artifact replace)

#### Scenario: Duplicate dump member fails before replace

- **WHEN** a Tatoeba dump archive has more than one member whose basename equals the required CSV name
- **THEN** loading that archive raises `SchemaError` with message `archive has duplicate {exact_member_name}` (and during `enrich build` this occurs before artifact replace)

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

For each gloss-retained spine identity, the system MAY attach at most one EN–RU example pair from the derived Tatoeba pairs list. Derived pairs MUST come only from `eng`/`rus` sentences linked in the pinned dumps and MUST carry sentence ids and author usernames from `sentences_detailed`. A candidate pair MUST have non-empty EN and RU text after strip, MUST contain the spine lemma as a whole token in the EN text after `str.lower`, and MUST have EN text length `len(en)` in the inclusive band 3..120 (Unicode code points). Among candidates that pass, the system MUST pick the first pair in derived-list order (stable: sorted by numeric `en_id` then `ru_id`, then first match in that order for each identity via existing first-pass selection). Failure to attach an example MUST NOT remove the gloss row.

#### Scenario: Matching example is attached

- **WHEN** a gloss-retained lemma has a derived pair whose EN text contains the lemma as a whole token within the length band and RU text is non-empty
- **THEN** `examples.csv` contains exactly one row for that spine identity with that EN/RU pair and usernames

#### Scenario: No example still keeps gloss row

- **WHEN** a gloss-retained lemma has no derived-pair candidate passing filters
- **THEN** the identity remains in `gloss.csv` and does not appear in `examples.csv`

#### Scenario: At most one example per identity

- **WHEN** multiple derived pairs pass filters for the same gloss-retained identity
- **THEN** only the first passing pair in selection order is written to `examples.csv`

### Requirement: Layered enrichment artifacts and manifest

A successful `enrich build` MUST write UTF-8 `gloss.csv` (header `lemma,pos,gloss_ru,match_kind`), `examples.csv` (header `lemma,pos,en_text,ru_text,en_id,ru_id,en_username,ru_username`), and `manifest.json` via temp files then replace in that order. Manifest MUST use `enrichment.v1` and MUST include pin metadata for all three pins, `spine_basename`, `spine_row_count`, `gloss_row_count`, `gloss_match_pos`, `gloss_match_lemma_fallback`, `example_row_count`, `pairs_source=tatoeba_exports`, `columns_gloss`, and `columns_examples`. A crash between replaces MAY leave a mismatched set until the next success. No Anki packages, forms stores, or merged spine.

#### Scenario: Successful build writes layered artifacts

- **WHEN** `enrich build` completes successfully
- **THEN** the output directory contains `gloss.csv`, `examples.csv`, and `manifest.json` consistent with the retained enrichment rows

#### Scenario: Manifest records coverage counters

- **WHEN** a successful manifest is written after enriching a spine with both POS and lemma-fallback gloss hits and some examples
- **THEN** the manifest includes `enrichment.v1`, gloss counts by match kind, example row count, input spine row count, and `pairs_source=tatoeba_exports`

#### Scenario: Failed build before replace leaves prior artifacts

- **WHEN** `enrich build` fails during cache resolution or join (before final replaces)
- **THEN** existing enrichment output artifacts are left unchanged

### Requirement: NOTICE draft documents enrichment license layers

The repository-root `NOTICE` MUST declare v1 non-commercial intent, FreeDict CC BY-SA obligations, Tatoeba example provenance under CC BY 2.0 FR with per-sentence author attribution, and spine-versus-enrichment separability. A successful `enrich build` MUST write the same NOTICE text into the enrichment output directory (identical bytes to the repo-root `NOTICE`). The enrichment package `NOTICE_TEXT` constant MUST match the repo-root `NOTICE` bytes.

#### Scenario: NOTICE draft exists after implementation

- **WHEN** the enrichment change implementation is complete
- **THEN** a `NOTICE` file at the repository root documents NC intent and enrichment license layers including Tatoeba CC BY 2.0 FR example provenance (not a pilot schema seed)

#### Scenario: NOTICE co-shipped with enrichment output

- **WHEN** `enrich build` completes successfully
- **THEN** the enrichment output directory contains a `NOTICE` file with identical bytes to the repository-root `NOTICE`
