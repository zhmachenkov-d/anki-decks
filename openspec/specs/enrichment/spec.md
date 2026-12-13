# enrichment Specification

## Purpose

Defines deterministic enrichment of a CEFR spine CSV with required Russian glosses from pinned FreeDict eng-rus data and optional EN–RU example pairs from a pilot pairs table that uses Tatoeba-export column schema (bundled seed in this change; full Tatoeba derive later), producing separable layered artifacts, match/coverage manifests, and a NOTICE draft—without morphology, Anki notes, or full-corpus polish.

## Requirements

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

The system SHALL keep a spine row in enrichment only when FreeDict yields a non-empty RU quote. Matching MUST use the spine lemma lowercased for identity. When that full lemma is present in the FreeDict index, selection MUST try `(lemma, aliased_pos)` first, then fall back to the first FreeDict entry for that lemma (including when spine POS has no alias), and MUST record match kind `pos` or `lemma_fallback`. When the full lemma is absent and the lemma contains `/`, the system MUST try each non-empty `/`-separated part in left-to-right order after strip and lowercasing, and MUST use the first part present in the index. Selection on that part MUST use the same POS-alias then first-entry rule, but the recorded match kind MUST be `slash_variant`. The written `lemma` MUST remain the original spine lemma lowercased, not the matched part. Output `lemma` values MUST be lowercased. Empty parts after strip MUST be skipped. The gloss MUST be the first RU quote of the chosen entry. A row MUST be dropped when neither the full lemma nor any `/` part yields a quote.

#### Scenario: POS alias match selects verb gloss

- **WHEN** a spine row `abandon,verb,...` matches a FreeDict entry with orth `abandon` and FreeDict POS `v` via the alias map
- **THEN** the gloss layer includes that row with the first RU quote from that verb entry and match kind `pos`

#### Scenario: Lemma fallback when POS does not align

- **WHEN** a spine row’s lemma exists in FreeDict but no entry matches after POS alias mapping
- **THEN** the gloss layer includes the row using the first FreeDict entry for that lemma and match kind `lemma_fallback`

#### Scenario: Missing gloss drops the spine row from enrichment

- **WHEN** a spine lemma has no FreeDict RU quote for the full lemma and no `/` part has a FreeDict RU quote
- **THEN** that spine identity does not appear in `gloss.csv` or `examples.csv`

#### Scenario: Slash variant uses the first FreeDict part

- **WHEN** the spine lemma is `airplane/aeroplane` and FreeDict has no orth for that full string but has an orth for `airplane`
- **THEN** `gloss.csv` contains that spine lemma with the gloss chosen for `airplane` and match kind `slash_variant`

#### Scenario: Exact lemma precedes slash parts

- **WHEN** the full spine lemma exists in FreeDict and also contains `/`
- **THEN** gloss selection uses the full lemma and match kind is `pos` or `lemma_fallback`, not `slash_variant`

#### Scenario: Left-to-right part wins when several parts hit

- **WHEN** the spine lemma is `center/centre` and both parts exist in FreeDict
- **THEN** the gloss is the one selected for `center` and match kind is `slash_variant`

#### Scenario: Empty slash parts are skipped

- **WHEN** the spine lemma is `airplane/` and FreeDict has `airplane` but not the full lemma
- **THEN** the gloss row uses the `airplane` quote with match kind `slash_variant` and lemma `airplane/`

#### Scenario: Later part is used when earlier parts miss

- **WHEN** the spine lemma is `check-in counter/check-in` and only `check-in` exists in FreeDict
- **THEN** the gloss is the one selected for `check-in` and match kind is `slash_variant`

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

### Requirement: Layered enrichment artifacts and manifest

A successful `enrich build` MUST write UTF-8 `gloss.csv` (header `lemma,pos,gloss_ru,match_kind`), `examples.csv` (header `lemma,pos,en_text,ru_text,en_id,ru_id,en_username,ru_username`), `forms.csv` (header `lemma,pos,forms`), and `manifest.json` via temp files then replace in that order (`gloss.csv` → `examples.csv` → `forms.csv` → `manifest.json` → `NOTICE`). `forms.csv` MUST be written even when zero form rows match (header only). Manifest MUST use `enrichment.v2` and MUST include pin metadata for all four pins, `spine_basename`, `spine_row_count`, `gloss_row_count`, `gloss_match_pos`, `gloss_match_lemma_fallback`, `gloss_match_slash_variant`, `example_row_count`, `forms_row_count`, `forms_match_pos`, `forms_match_lemma_fallback`, `pairs_source=tatoeba_exports`, `columns_gloss`, `columns_examples`, and `columns_forms`. `gloss_match_pos`, `gloss_match_lemma_fallback`, and `gloss_match_slash_variant` MUST sum to `gloss_row_count`. `forms_row_count` MUST equal the number of data rows written to `forms.csv`. `forms_match_pos` / `forms_match_lemma_fallback` MUST count attached rows by match kind. A crash between replaces MAY leave a mismatched set until the next success. No Anki packages or merged spine.

#### Scenario: Successful build writes layered artifacts

- **WHEN** `enrich build` completes successfully
- **THEN** the output directory contains `gloss.csv`, `examples.csv`, `forms.csv`, and `manifest.json` consistent with the retained enrichment rows

#### Scenario: Zero form matches still writes forms.csv header

- **WHEN** `enrich build` completes successfully and no gloss-retained identity receives forms
- **THEN** `forms.csv` exists with header `lemma,pos,forms` and no data rows, and `forms_row_count` is 0

#### Scenario: Manifest records coverage counters

- **WHEN** a successful manifest is written after enriching a spine with POS, lemma-fallback, and slash-variant gloss hits, some examples, and some forms (POS and single-POS lemma fallback)
- **THEN** the manifest includes `enrichment.v2`, gloss counts by match kind including `gloss_match_slash_variant`, example row count, `forms_row_count`, `forms_match_pos`, `forms_match_lemma_fallback`, input spine row count, and `pairs_source=tatoeba_exports`

#### Scenario: Failed build before replace leaves prior artifacts

- **WHEN** `enrich build` fails during cache resolution or join (before final replaces)
- **THEN** existing enrichment output artifacts are left unchanged

### Requirement: NOTICE draft documents enrichment license layers

The repository-root `NOTICE` MUST declare v1 non-commercial intent, FreeDict CC BY-SA obligations, Tatoeba example provenance under CC BY 2.0 FR with per-sentence author attribution, kaikki/Wiktionary-derived morph forms under CC BY-SA (with GFDL upstream note), LexiCore-5000 spine overlay under CC BY 4.0 with attribution, and spine-versus-enrichment separability. A successful `enrich build` MUST write the same NOTICE text into the enrichment output directory (identical bytes to the repo-root `NOTICE`). The enrichment package `NOTICE_TEXT` constant MUST match the repo-root `NOTICE` bytes.

#### Scenario: NOTICE draft exists after implementation

- **WHEN** the LexiCore overlay change implementation is complete
- **THEN** a `NOTICE` file at the repository root documents NC intent and enrichment license layers including Tatoeba CC BY 2.0 FR example provenance, Wiktionary/kaikki morph forms CC BY-SA, and LexiCore-5000 CC BY 4.0 spine overlay attribution

#### Scenario: NOTICE co-shipped with enrichment output

- **WHEN** `enrich build` completes successfully
- **THEN** the enrichment output directory contains a `NOTICE` file with identical bytes to the repository-root `NOTICE`
