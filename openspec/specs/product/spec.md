# product Specification

## Purpose

Defines durable product constraints for vocabulary spine selection, Anki deck packaging shape, redistribution intent, and license/NOTICE deliverables so later pipeline phases do not re-litigate settled decisions.

## Requirements

### Requirement: CEFR spine covers A1 through C2 via CEFR-J and Octanove

The system SHALL treat CEFR-J Vocabulary Profile for bands A1–B2 combined with Octanove for bands C1–C2 as the primary vocabulary spine. A pinned merge artifact of those two named sources MAY be used for ingest convenience, but MUST remain provenance-traceable to CEFR-J and Octanove (pin URL/checksums are an implementation detail of a later ingest change and MUST NOT reopen the product spine choice). The default v1 spine inventory MUST include headwords through CEFR band C2. C2-labeled rows MUST originate from Octanove C2 (or the C2 band of a pin that merges those named sources).

#### Scenario: Primary spine identity

- **WHEN** a change selects or builds the vocabulary inventory used for deck export
- **THEN** the primary spine sources are CEFR-J (A1–B2) and Octanove (C1–C2), or a single pin whose provenance traces only to those two sources — not LexiCore-5000 alone

#### Scenario: C2 coverage required for default inventory

- **WHEN** the default v1 spine inventory is produced
- **THEN** the inventory includes rows for CEFR band C2 whose provenance is Octanove C2 (or the C2 band of the named-source pin)

### Requirement: LexiCore-5000 is an optional A1–C1 overlay

The system SHALL left-join LexiCore-5000 onto spine rows during `spine build` for a closed set of overlay purposes only: selection rank, frequency evidence, and coverage statistics on A1–C1 (Oxford-likeness comparison datasets remain out of this change). The LexiCore pin MUST be required for a successful `spine build` once this overlay ships. The system MUST NOT use LexiCore-5000 as the sole spine. The system MUST NOT use LexiCore presence or absence to include or exclude spine membership for any CEFR band (A1–C2). The system MUST NEVER ship LexiCore POS as card or note metadata; if spine POS is missing, POS MUST be omitted or marked unknown — not filled from LexiCore. Overlay join key MUST be lemma (not lemma×POS).

#### Scenario: Overlay does not remove C2

- **WHEN** LexiCore-5000 is joined as an overlay during spine processing
- **THEN** every C2-only spine row remains in the inventory

#### Scenario: Overlay does not filter A1–C1 membership

- **WHEN** LexiCore-5000 is joined as an overlay during spine processing
- **THEN** every A1–C1 spine row remains in the inventory even if LexiCore has no matching row

#### Scenario: LexiCore POS never card metadata

- **WHEN** card or note metadata includes part of speech
- **THEN** POS comes from CEFR-J/Octanove (or the named-source pin), or is omitted/unknown — never from LexiCore POS fields

### Requirement: One hierarchical deck by CEFR band

For v1 redistributable export, Anki packages SHALL be packaged as one hierarchical deck with a single root deck and CEFR subdecks for bands A1 through C2. Separate per-band redistributable deck products MUST NOT be the v1 shipping shape (non-product debug dumps are out of product scope).

#### Scenario: Default packaging shape

- **WHEN** the v1 redistributable A1–C2 export is packed into an importable Anki package
- **THEN** the package contains one root deck and subdecks corresponding to CEFR bands A1…C2

### Requirement: Non-commercial redistribution intent

Redistributable deck builds and derived vocabulary artifacts for v1 MUST declare non-commercial redistribution intent in the co-shipped project `NOTICE` file. Pipeline source selection MUST NOT adopt a source that requires commercial redistribution without an explicit superseding change. Optional NC-licensed signals (for example EFLLex as an A1–C1 difficulty signal) are compatible with this intent and MUST NOT redefine the primary CEFR spine.

#### Scenario: NC declared on redistributable output

- **WHEN** a redistributable Anki package or enriched dataset is produced for sharing
- **THEN** the co-shipped `NOTICE` file declares non-commercial redistribution intent for v1

#### Scenario: NC-compatible optional signals allowed

- **WHEN** an optional enrichment source is licensed CC BY-NC-SA (for example EFLLex as a difficulty signal)
- **THEN** using that source is compatible with stated non-commercial intent and MUST NOT by itself redefine the primary CEFR spine

### Requirement: License composition and NOTICE are first-class deliverables

Any redistributable deck build that incorporates third-party vocabulary or enrichment data MUST co-ship a project `NOTICE` file with the `.apkg` and/or enriched dataset deliverable that documents license layers in use (including CEFR-J citation obligations and CC BY / BY-SA components). For redistributable builds, spine data and enrichment data MUST remain separable artifacts. The system MUST NOT redistribute Oxford wordlists or LexiDeck paid translations/audio as project data.

#### Scenario: NOTICE co-shipped with redistributable build

- **WHEN** a redistributable Anki package or enriched dataset is produced for sharing
- **THEN** a `NOTICE` file documenting applicable license layers is co-shipped with that deliverable

#### Scenario: Proprietary lists excluded

- **WHEN** sources are selected for spine or enrichment
- **THEN** Oxford 3000/5000 lists and LexiDeck paid content are not packaged as project redistributable data
