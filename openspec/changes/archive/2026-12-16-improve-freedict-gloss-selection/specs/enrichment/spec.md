# Spec Delta: enrichment

## ADDED Requirements

### Requirement: Package gloss override table

The system SHALL load a package-bundled UTF-8 CSV override table with header exactly `lemma,pos,gloss_ru`. Each data row MUST have non-empty `lemma`, `pos`, and `gloss_ru` after strip. Lookup keys MUST be `(lemma.lowercased(), pos)` using the spine POS string (not FreeDict aliases). Duplicate keys MUST keep the first row in file order. The override table MUST NOT be an enrichment pin and MUST NOT be downloaded.

#### Scenario: Override CSV is package-bundled

- **WHEN** `enrich build` runs
- **THEN** gloss overrides are read from the enrichment package resource, not from the enrichment cache pins

#### Scenario: Duplicate override keys keep first

- **WHEN** the override CSV contains two rows with the same lowercased lemma and same `pos`
- **THEN** only the first row’s `gloss_ru` is used for that key

### Requirement: In-entry RU quote ranking

When selecting a gloss from a FreeDict entry that has one or more RU quotes, the system MUST NOT always use quote order position 0. It MUST choose the quote with the lowest demotion score, breaking ties by earlier quote order in the entry. Demotion scoring MUST be deterministic and offline. Score terms MUST be exactly: `+1000` if the quote contains no code point in U+0400..U+04FF; `+100` if the stress-stripped casefolded form is in the demote-exact set `{везде, лайк, лайкать, лайкнуть, жопа, задница, попа, ягодицы}`; `+50` if that normalized form starts with any of the demote-prefixes `(лайк, жоп, задниц)`; `+20` if after removing FreeDict stress marks (U+0301 only) the entire quote matches a single Cyrillic proper-name token `^[А-ЯЁ][а-яё]+(?:-[А-ЯЁа-яё]+)*$`; plus `len(quote) // 40`. The FreeDict index MUST NOT store entries with an empty quotes list; ranking MUST only run on non-empty quote lists.

#### Scenario: Later learner gloss beats earlier slang

- **WHEN** a FreeDict verb entry for `like` has quotes ordered `лайкать`, then later `нравиться`
- **THEN** gloss selection for spine `like,verb` yields `нравиться` (after ranking), not `лайкать`

#### Scenario: Later abroad gloss beats earlier everywhere

- **WHEN** a FreeDict adverb entry for `abroad` has quotes ordered `везде`, then later `за границей`
- **THEN** gloss selection for spine `abroad,adverb` yields `за границей`

#### Scenario: Latin-only quote loses to Cyrillic

- **WHEN** an entry’s quotes are `CD-ROM` then a Cyrillic gloss
- **THEN** the Cyrillic gloss is selected

## MODIFIED Requirements

### Requirement: Gloss join requires RU gloss with POS-then-lemma matching

The system SHALL keep a spine row in enrichment when either (a) a package gloss override yields a non-empty `gloss_ru` for `(lemma.lowercased(), spine pos)`, or (b) FreeDict yields a non-empty ranked RU quote for that identity. Override MUST take precedence over FreeDict and MUST record match kind `override`. Matching for FreeDict MUST use the spine lemma lowercased for identity. The POS alias map MUST include `modal auxiliary` → FreeDict POS `v`. When the full lemma is present in the FreeDict index and no override applies, selection MUST try `(lemma, aliased_pos)` first, then fall back to the first FreeDict entry for that lemma (including when spine POS has no alias), and MUST record match kind `pos` or `lemma_fallback`. When the full lemma is absent, no override applies, and the lemma contains `/`, the system MUST try each non-empty `/`-separated part in left-to-right order after strip and lowercasing, and MUST use the first part present in the index. Selection on that part MUST use the same POS-alias then first-entry rule and the in-entry quote ranking defined in Requirement "In-entry RU quote ranking", but the recorded match kind MUST be `slash_variant`. The written `lemma` MUST remain the original spine lemma lowercased, not the matched part. Output `lemma` values MUST be lowercased. Empty parts after strip MUST be skipped. The FreeDict gloss MUST be the ranked RU quote of the chosen entry per that ranking requirement (not unconditionally the first quote). A row MUST be dropped when no override exists and neither the full lemma nor any `/` part yields a quote.

#### Scenario: POS alias match selects verb gloss

- **WHEN** a spine row `abandon,verb,...` matches a FreeDict entry with orth `abandon` and FreeDict POS `v` via the alias map
- **THEN** the gloss layer includes that row with the ranked RU quote from that verb entry and match kind `pos`

#### Scenario: Lemma fallback when POS does not align

- **WHEN** a spine row’s lemma exists in FreeDict but no entry matches after POS alias mapping
- **THEN** the gloss layer includes the row using the first FreeDict entry for that lemma (ranked quote) and match kind `lemma_fallback`

#### Scenario: Missing gloss drops the spine row from enrichment

- **WHEN** a spine lemma has no override and no FreeDict RU quote for the full lemma and no `/` part has a FreeDict RU quote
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

#### Scenario: Modal auxiliary aliases to FreeDict verb

- **WHEN** a spine row is `can,modal auxiliary` and FreeDict has a verb entry for `can` whose ranked gloss is `мочь`
- **THEN** `gloss.csv` includes that row with gloss `мочь` and match kind `pos`

#### Scenario: Override precedes FreeDict

- **WHEN** the override table has `will,modal auxiliary,будет` and FreeDict would otherwise yield a different gloss for that identity
- **THEN** `gloss.csv` includes `will` with gloss `будет` and match kind `override`

#### Scenario: Override retains row without FreeDict

- **WHEN** the override table has a non-empty gloss for `(lemma, pos)` and FreeDict has no quote for that lemma or its `/` parts
- **THEN** `gloss.csv` still includes that identity with the override gloss and match kind `override`

#### Scenario: Override-retained identity remains eligible for examples

- **WHEN** an identity is retained solely via override and a derived Tatoeba pair passes the existing example filters for that spine lemma
- **THEN** `examples.csv` MAY include that identity under the same optional example attach rules as other gloss-retained rows

### Requirement: Layered enrichment artifacts and manifest

A successful `enrich build` MUST write UTF-8 `gloss.csv` (header `lemma,pos,gloss_ru,match_kind`), `examples.csv` (header `lemma,pos,en_text,ru_text,en_id,ru_id,en_username,ru_username`), `forms.csv` (header `lemma,pos,forms`), and `manifest.json` via temp files then replace in that order (`gloss.csv` → `examples.csv` → `forms.csv` → `manifest.json` → `NOTICE`). `forms.csv` MUST be written even when zero form rows match (header only). Manifest MUST use `enrichment.v3` and MUST include pin metadata for all four pins, `spine_basename`, `spine_row_count`, `gloss_row_count`, `gloss_match_pos`, `gloss_match_lemma_fallback`, `gloss_match_slash_variant`, `gloss_match_override`, `example_row_count`, `forms_row_count`, `forms_match_pos`, `forms_match_lemma_fallback`, `pairs_source=tatoeba_exports`, `columns_gloss`, `columns_examples`, and `columns_forms`. `gloss_match_pos`, `gloss_match_lemma_fallback`, `gloss_match_slash_variant`, and `gloss_match_override` MUST sum to `gloss_row_count`. `forms_row_count` MUST equal the number of data rows written to `forms.csv`. `forms_match_pos` / `forms_match_lemma_fallback` MUST count attached rows by match kind. A crash between replaces MAY leave a mismatched set until the next success. No Anki packages or merged spine.

#### Scenario: Successful build writes layered artifacts

- **WHEN** `enrich build` completes successfully
- **THEN** the output directory contains `gloss.csv`, `examples.csv`, `forms.csv`, and `manifest.json` consistent with the retained enrichment rows

#### Scenario: Zero form matches still writes forms.csv header

- **WHEN** `enrich build` completes successfully and no gloss-retained identity receives forms
- **THEN** `forms.csv` exists with header `lemma,pos,forms` and no data rows, and `forms_row_count` is 0

#### Scenario: Manifest records coverage counters

- **WHEN** a successful manifest is written after enriching a spine with POS, lemma-fallback, slash-variant, and override gloss hits, some examples, and some forms (POS and single-POS lemma fallback)
- **THEN** the manifest includes `enrichment.v3`, gloss counts by match kind including `gloss_match_slash_variant` and `gloss_match_override`, example row count, `forms_row_count`, `forms_match_pos`, `forms_match_lemma_fallback`, input spine row count, and `pairs_source=tatoeba_exports`

#### Scenario: Failed build before replace leaves prior artifacts

- **WHEN** `enrich build` fails during cache resolution or join (before final replaces)
- **THEN** existing enrichment output artifacts are left unchanged

#### Scenario: Override counter included in gloss sum

- **WHEN** a successful build writes three gloss rows with kinds `pos`, `override`, and `slash_variant`
- **THEN** `gloss_match_pos + gloss_match_lemma_fallback + gloss_match_slash_variant + gloss_match_override` equals `gloss_row_count`
