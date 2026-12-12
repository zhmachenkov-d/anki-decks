# Spec Delta: enrichment

## MODIFIED Requirements

### Requirement: NOTICE draft documents enrichment license layers

The repository-root `NOTICE` MUST declare v1 non-commercial intent, FreeDict CC BY-SA obligations, Tatoeba example provenance under CC BY 2.0 FR with per-sentence author attribution, kaikki/Wiktionary-derived morph forms under CC BY-SA (with GFDL upstream note), LexiCore-5000 spine overlay under CC BY 4.0 with attribution, and spine-versus-enrichment separability. A successful `enrich build` MUST write the same NOTICE text into the enrichment output directory (identical bytes to the repo-root `NOTICE`). The enrichment package `NOTICE_TEXT` constant MUST match the repo-root `NOTICE` bytes.

#### Scenario: NOTICE draft exists after implementation

- **WHEN** the LexiCore overlay change implementation is complete
- **THEN** a `NOTICE` file at the repository root documents NC intent and enrichment license layers including Tatoeba CC BY 2.0 FR example provenance, Wiktionary/kaikki morph forms CC BY-SA, and LexiCore-5000 CC BY 4.0 spine overlay attribution

#### Scenario: NOTICE co-shipped with enrichment output

- **WHEN** `enrich build` completes successfully
- **THEN** the enrichment output directory contains a `NOTICE` file with identical bytes to the repository-root `NOTICE`
