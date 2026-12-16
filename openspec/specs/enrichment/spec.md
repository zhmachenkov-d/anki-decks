# enrichment Specification

## Purpose

Defines deterministic enrichment of a CEFR spine CSV with required Russian glosses from pinned FreeDict eng-rus data and optional EN–RU example pairs from a pilot pairs table that uses Tatoeba-export column schema (bundled seed in this change; full Tatoeba derive later), producing separable layered artifacts, match/coverage manifests, and a NOTICE draft—without morphology, Anki notes, or full-corpus polish.

## Requirements

### Requirement: Enrichment pins cover FreeDict gloss and Tatoeba pairs

The system SHALL use exactly five enrichment pins: FreeDict eng-rus, Tatoeba `sentences_detailed` export archive, Tatoeba `links` export archive, `morph_forms` (kaikki-derived filtered comma-CSV), and `kaikki_gloss` (kaikki-derived RU gloss CSV). Each pin MUST record id, filename, sha256, license, and attribution. FreeDict and Tatoeba dump pins MUST record HTTPS URLs on allowlisted hosts (`download.freedict.org`, `downloads.tatoeba.org` under `/exports/`). The morph and kaikki_gloss pin URLs MUST be empty (package-bundled). LexiDeck, Oxford lists, raw kaikki dumps, and package-bundled pilot Tatoeba pair seeds MUST NOT be enrichment sources.

#### Scenario: Pin configuration names both sources

- **WHEN** the enrichment pin configuration is loaded
- **THEN** it includes distinct entries for FreeDict, Tatoeba sentences_detailed, Tatoeba links, morph_forms, and kaikki_gloss, each with filename, sha256, license, and attribution fields

#### Scenario: Unresolved FreeDict checksum mismatch fails the build

- **WHEN** FreeDict source bytes’ SHA-256 does not match the pin after cache resolution rules (offline mismatch, or online re-fetch that still mismatches)
- **THEN** `enrich build` exits non-zero and does not publish a new successful enrichment artifact set

#### Scenario: Unresolved Tatoeba dump checksum mismatch fails the build

- **WHEN** a Tatoeba dump pin’s cached bytes SHA-256 does not match the pin after cache resolution rules
- **THEN** `enrich build` exits non-zero and does not publish a new successful enrichment artifact set

### Requirement: Hybrid FreeDict cache with offline tests

The system SHALL resolve FreeDict and Tatoeba dump pin bytes from a local cache directory when present and valid, and MAY download into that cache on miss or checksum mismatch when network use is allowed. Downloads MUST use HTTPS to allowlisted hosts only (`download.freedict.org` and `downloads.tatoeba.org`), MUST NOT follow HTTP redirects, MUST enforce a maximum response size of 512 MiB (`MAX_DOWNLOAD_BYTES`), MUST use a download socket timeout of 600 seconds for all pin downloads (including FreeDict), and MUST reject pin filenames that are not a single path basename. The morph and kaikki_gloss pins MUST resolve via cache hit or package-bundle copy (never HTTP), with bundle copy attempted before treating an offline cache miss as fatal. Automated enrichment tests MUST use in-repo fixtures and MUST NOT require network access. Tests MUST cover the offline morph and kaikki_gloss cache-miss → bundle-copy paths (not only a pre-seeded cache).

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

### Requirement: Kaikki gloss extract pin supplies primary RU glosses

The system SHALL include an enrichment pin `kaikki_gloss`: a UTF-8 comma-CSV filtered extract derived from Wiktionary via kaikki (not a raw kaikki dump), filename `kaikki-en-ru-gloss.csv`, header exactly `lemma,pos,gloss_ru`. The pin MUST record id, filename, sha256, license exactly `CC BY-SA 4.0`, and attribution; its URL MUST be the empty string. On cache miss with a valid package bundle, the system MUST copy the bundled file into the enrichment cache (no network) even when `--offline` is set. When the cache file is missing and the bundle is missing or its SHA-256 mismatches the pin, `enrich build` MUST exit non-zero without publishing a new successful artifact set. Raw kaikki dumps MUST NOT be enrichment sources. At join load time the kaikki CSV MUST use keys `(lemma.lowercased(), pos)` after strip, MUST skip rows with empty lemma/pos/gloss_ru after strip, and MUST keep first-wins on duplicate keys.

#### Scenario: Pin configuration includes kaikki_gloss

- **WHEN** the enrichment pin configuration is loaded
- **THEN** it includes `kaikki_gloss` with empty URL, filename `kaikki-en-ru-gloss.csv`, and license `CC BY-SA 4.0`

#### Scenario: Offline kaikki_gloss cache miss copies bundled extract

- **WHEN** the user runs `anki-decks enrich build --offline` and the kaikki_gloss pin file is missing from the cache but the package bundle is present with matching sha256
- **THEN** the build copies the bundled file into the cache and proceeds without network

#### Scenario: Offline kaikki_gloss miss with missing bundle fails

- **WHEN** the user runs `anki-decks enrich build --offline` and the kaikki_gloss pin is missing from the cache and the package bundle is absent
- **THEN** the process exits non-zero without downloading and without replacing enrichment artifacts

#### Scenario: Offline kaikki_gloss miss with mismatched bundle fails

- **WHEN** the user runs `anki-decks enrich build --offline` and the kaikki_gloss pin is missing from the cache and the package bundle is present but its SHA-256 does not match the pin
- **THEN** the process exits non-zero without downloading and without replacing enrichment artifacts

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

### Requirement: Package gloss override table

The system SHALL load a package-bundled UTF-8 CSV override table with header exactly `lemma,pos,gloss_ru`. Each data row MUST have non-empty `lemma`, `pos`, and `gloss_ru` after strip. Lookup keys MUST be `(lemma.lowercased(), pos)` using the spine POS string. Duplicate keys MUST keep the first row in file order. The override table MUST NOT be an enrichment pin and MUST NOT be downloaded. The packaged override table MUST include pedagogical golden rows `act,noun,действие`, `do,verb,делать`, and `achieve,verb,достигать` (additional rows MAY exist; first-wins on load).

#### Scenario: Override CSV is package-bundled

- **WHEN** `enrich build` runs
- **THEN** gloss overrides are read from the enrichment package resource, not from the enrichment cache pins

#### Scenario: Duplicate override keys keep first

- **WHEN** the override CSV contains two rows with the same lowercased lemma and same `pos`
- **THEN** only the first row’s `gloss_ru` is used for that key

#### Scenario: Golden pedagogical overrides are packaged

- **WHEN** the package gloss override table is loaded
- **THEN** it yields `действие` for `(act, noun)`, `делать` for `(do, verb)`, and `достигать` for `(achieve, verb)`

### Requirement: In-entry RU quote ranking for FreeDict fallback

When selecting a gloss from a FreeDict entry that has one or more RU quotes, the system MUST choose the quote with the lowest demotion score, breaking ties by earlier quote order. Demotion scoring MUST be deterministic and offline. Score terms MUST be exactly: `+1000` if the quote contains no code point in U+0400..U+04FF; `+100` if the stress-stripped casefolded form is in `{везде, лайк, лайкать, лайкнуть, жопа, задница, попа, ягодицы}`; `+50` if that normalized form starts with any of `(лайк, жоп, задниц)`; `+20` if after removing U+0301 only the quote matches `^[А-ЯЁ][а-яё]+(?:-[А-ЯЁа-яё]+)*$`; plus `len(quote) // 40`.

#### Scenario: Later learner gloss beats earlier slang

- **WHEN** a FreeDict verb entry for `like` has quotes ordered `лайкать`, then later `нравиться`
- **THEN** FreeDict fallback selection for spine `like,verb` yields `нравиться`, not `лайкать`

### Requirement: Kaikki RU translation ranking at extract time

When building `kaikki-en-ru-gloss.csv`, for each retained `(lemma, spine_pos)` the extract MUST accumulate RU translation candidates across all matching English Wiktionary/kaikki JSONL objects for that identity (not first-object-wins). A translation candidate MUST be taken only from translation objects on the entry’s top-level `translations` list and/or `senses[].translations[]` lists that are objects with `lang_code` equal to `"ru"` and a non-empty `word` string after strip; other language discriminators MUST NOT be accepted. For each distinct gloss string, the extract MUST count how many sense-level translation hits contributed that string (cross-sense frequency). The written `gloss_ru` MUST be chosen by: lowest FreeDict demotion score (same terms as Requirement "In-entry RU quote ranking for FreeDict fallback"); among demotion ties, highest cross-sense frequency; among remaining ties, earlier first-seen candidate order. Identities with no RU translation candidates MUST be omitted from the extract (ranker MUST NOT run on an empty list). The extract MUST filter to spine lemmas and mapped spine POS only. The extract MUST NOT invent kaikki cross-POS or lemma-only rows.

#### Scenario: Frequency breaks demotion ties

- **WHEN** kaikki yields multiple RU translations for one identity that all have demotion score 0, and `действие` appears in more senses than `акт`
- **THEN** the written extract row’s `gloss_ru` is `действие`

#### Scenario: No RU translations omits extract row

- **WHEN** a spine identity has no RU translation candidates in kaikki
- **THEN** that identity does not appear in `kaikki-en-ru-gloss.csv`

#### Scenario: Non-ru lang_code translations are ignored

- **WHEN** a translation object has `word` set but `lang_code` is not `ru`
- **THEN** that object does not enter the candidate list for ranking

### Requirement: Gloss join requires RU gloss with POS-then-lemma matching

The system SHALL keep a spine row in enrichment when a non-empty `gloss_ru` is obtained in this precedence order: (1) package gloss override for `(lemma.lowercased(), spine pos)`; (2) kaikki_gloss CSV exact `(lemma.lowercased(), spine pos)`; (3) FreeDict ranked selection. Kaikki MUST NOT use slash-part resolution and MUST NOT use cross-POS or lemma-only fallback; when exact kaikki misses, selection continues at FreeDict. FreeDict selection MUST use the spine lemma lowercased for identity. The POS alias map MUST be exactly the enrichment `POS_ALIASES` map in code (`noun`→`n`, `verb`→`v`, `adjective`→`adj`, `adverb`→`adv`, `pronoun`→`pronoun`, `preposition`→`preposition`, `conjunction`→`conjunction`, `interjection`→`interjection`, `determiner`→`determiner`, `numeral`→`numeral`, `particle`→`particle`, `prefix`→`prefix`, `suffix`→`suffix`, `modal auxiliary`→`v`). When the full lemma is present in the FreeDict index and no earlier step applied, selection MUST try `(lemma, aliased_pos)` first, then fall back to the first FreeDict entry for that lemma (including when spine POS has no alias), and MUST record match kind `pos` or `lemma_fallback`, using in-entry quote ranking from Requirement "In-entry RU quote ranking for FreeDict fallback". When the full lemma is absent from FreeDict, no earlier step applied, and the lemma contains `/`, the system MUST try each non-empty `/`-separated part in left-to-right order after strip and lowercasing, use the first part present in the FreeDict index with the same POS-alias then first-entry rule and ranking, and MUST record match kind `slash_variant`. Override MUST record `override`. Exact kaikki hits MUST record `kaikki`. Written `lemma` MUST remain the original spine lemma lowercased. Empty FreeDict slash parts after strip MUST be skipped. A row MUST be dropped when none of the three steps yield a gloss.

#### Scenario: POS alias match selects verb gloss

- **WHEN** a spine row `abandon,verb,...` has no override and no kaikki_gloss row, and FreeDict matches orth `abandon` POS `v` via the alias map
- **THEN** the gloss layer includes that row with the ranked RU quote from that verb entry and match kind `pos`

#### Scenario: Lemma fallback when POS does not align

- **WHEN** a spine row’s lemma has no override and no kaikki_gloss row, exists in FreeDict, but no entry matches after POS alias mapping
- **THEN** the gloss layer includes the row using the first FreeDict entry for that lemma (ranked quote) and match kind `lemma_fallback`

#### Scenario: Missing gloss drops the spine row from enrichment

- **WHEN** a spine lemma has no override, no exact kaikki_gloss row, and no FreeDict RU quote for the full lemma or any `/` part
- **THEN** that spine identity does not appear in `gloss.csv` or `examples.csv`

#### Scenario: Slash variant uses the first FreeDict part

- **WHEN** the spine lemma is `airplane/aeroplane`, no override, no exact kaikki_gloss row, FreeDict has no orth for the full string but has `airplane`
- **THEN** `gloss.csv` contains that spine lemma with the gloss chosen for `airplane` and match kind `slash_variant`

#### Scenario: Exact lemma precedes slash parts

- **WHEN** the full spine lemma exists in FreeDict (FreeDict path) and also contains `/`
- **THEN** FreeDict gloss selection uses the full lemma and match kind is `pos` or `lemma_fallback`, not `slash_variant`

#### Scenario: Left-to-right part wins when several parts hit

- **WHEN** the spine lemma is `center/centre`, FreeDict path applies, and both parts exist in FreeDict
- **THEN** the gloss is the one selected for `center` and match kind is `slash_variant`

#### Scenario: Empty slash parts are skipped

- **WHEN** the spine lemma is `airplane/`, FreeDict path applies, and FreeDict has `airplane` but not the full lemma
- **THEN** the gloss row uses the `airplane` quote with match kind `slash_variant` and lemma `airplane/`

#### Scenario: Later part is used when earlier parts miss

- **WHEN** the spine lemma is `check-in counter/check-in`, FreeDict path applies, and only `check-in` exists in FreeDict
- **THEN** the gloss is the one selected for `check-in` and match kind is `slash_variant`

#### Scenario: Kaikki primary precedes FreeDict

- **WHEN** no override applies, kaikki_gloss has `house,noun,дом`, and FreeDict would yield a different gloss for that identity
- **THEN** `gloss.csv` includes `house` with gloss `дом` and match kind `kaikki`

#### Scenario: FreeDict fallback when kaikki misses

- **WHEN** a spine identity has no override and no exact kaikki_gloss row, but FreeDict yields a ranked gloss
- **THEN** `gloss.csv` includes that identity with the FreeDict gloss and a FreeDict match kind

#### Scenario: Override precedes kaikki

- **WHEN** the override table has a non-empty gloss for `(lemma, pos)` and kaikki_gloss would otherwise yield a different gloss
- **THEN** `gloss.csv` includes that identity with the override gloss and match kind `override`

#### Scenario: Kaikki does not slash-resolve

- **WHEN** the spine lemma is `airplane/aeroplane`, no override, kaikki_gloss has no full-lemma row but has `airplane` with the same spine pos, and FreeDict would also yield a gloss for a slash part
- **THEN** `gloss.csv` uses the FreeDict slash path with match kind `slash_variant`, not `kaikki`

#### Scenario: Kaikki does not lemma-fallback across POS

- **WHEN** kaikki_gloss has a row for `(lemma, noun)` only and the spine row is `(lemma, verb)` with no override
- **THEN** selection does not use the noun kaikki gloss and continues to FreeDict for that verb identity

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

A successful `enrich build` MUST write UTF-8 `gloss.csv` (header `lemma,pos,gloss_ru,match_kind`), `examples.csv` (header `lemma,pos,en_text,ru_text,en_id,ru_id,en_username,ru_username`), `forms.csv` (header `lemma,pos,forms`), and `manifest.json` via temp files then replace in that order (`gloss.csv` → `examples.csv` → `forms.csv` → `manifest.json` → `NOTICE`). `forms.csv` MUST be written even when zero form rows match (header only). Manifest MUST use `enrichment.v4` and MUST include pin metadata for all five pins, `spine_basename`, `spine_row_count`, `gloss_row_count`, `gloss_match_pos`, `gloss_match_lemma_fallback`, `gloss_match_slash_variant`, `gloss_match_override`, `gloss_match_kaikki`, `example_row_count`, `forms_row_count`, `forms_match_pos`, `forms_match_lemma_fallback`, `pairs_source=tatoeba_exports`, `columns_gloss`, `columns_examples`, and `columns_forms`. `gloss_match_pos`, `gloss_match_lemma_fallback`, `gloss_match_slash_variant`, `gloss_match_override`, and `gloss_match_kaikki` MUST sum to `gloss_row_count`. `forms_row_count` MUST equal the number of data rows written to `forms.csv`. A crash between replaces MAY leave a mismatched set until the next success. No Anki packages or merged spine.

#### Scenario: Successful build writes layered artifacts

- **WHEN** `enrich build` completes successfully
- **THEN** the output directory contains `gloss.csv`, `examples.csv`, `forms.csv`, and `manifest.json` consistent with the retained enrichment rows

#### Scenario: Zero form matches still writes forms.csv header

- **WHEN** `enrich build` completes successfully and no gloss-retained identity receives forms
- **THEN** `forms.csv` exists with header `lemma,pos,forms` and no data rows, and `forms_row_count` is 0

#### Scenario: Manifest records coverage counters

- **WHEN** a successful manifest is written after enriching a spine with POS, lemma-fallback, slash-variant, override, and kaikki gloss hits, some examples, and some forms
- **THEN** the manifest includes `enrichment.v4`, gloss counts by match kind including `gloss_match_kaikki` and `gloss_match_override`, example row count, forms counters, input spine row count, and `pairs_source=tatoeba_exports`

#### Scenario: Failed build before replace leaves prior artifacts

- **WHEN** `enrich build` fails during cache resolution or join (before final replaces)
- **THEN** existing enrichment output artifacts are left unchanged

#### Scenario: Kaikki counter included in gloss sum

- **WHEN** a successful build writes gloss rows including kinds `kaikki` and `pos`
- **THEN** `gloss_match_pos + gloss_match_lemma_fallback + gloss_match_slash_variant + gloss_match_override + gloss_match_kaikki` equals `gloss_row_count`

### Requirement: NOTICE draft documents enrichment license layers

The repository-root `NOTICE` MUST declare v1 non-commercial intent, FreeDict CC BY-SA 3.0 obligations (including FreeDict as gloss fallback), Tatoeba example provenance under CC BY 2.0 FR with per-sentence author attribution, kaikki/Wiktionary-derived morph forms and primary RU gloss extract under CC BY-SA (primary gloss pin license CC BY-SA 4.0, with GFDL upstream note), LexiCore-5000 spine overlay under CC BY 4.0 with attribution, and spine-versus-enrichment separability. The NOTICE MUST state that joined `gloss.csv` may mix kaikki-primary and FreeDict-fallback rows and that `match_kind` records which source won. A successful `enrich build` MUST write the same NOTICE text into the enrichment output directory (identical bytes to the repo-root `NOTICE`). The enrichment package `NOTICE_TEXT` constant MUST match the repo-root `NOTICE` bytes.

#### Scenario: NOTICE draft exists after implementation

- **WHEN** the kaikki primary gloss change implementation is complete
- **THEN** a `NOTICE` file at the repository root documents NC intent and enrichment license layers including primary Wiktionary/kaikki RU glosses CC BY-SA, FreeDict gloss fallback CC BY-SA 3.0, Tatoeba CC BY 2.0 FR example provenance, and LexiCore-5000 CC BY 4.0 spine overlay attribution

#### Scenario: NOTICE co-shipped with enrichment output

- **WHEN** `enrich build` completes successfully
- **THEN** the enrichment output directory contains a `NOTICE` file with identical bytes to the repository-root `NOTICE`
