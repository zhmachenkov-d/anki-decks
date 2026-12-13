# Spec Delta: enrichment

## MODIFIED Requirements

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
