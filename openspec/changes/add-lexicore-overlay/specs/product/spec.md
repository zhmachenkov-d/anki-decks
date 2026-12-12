# Spec Delta: product

## MODIFIED Requirements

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
