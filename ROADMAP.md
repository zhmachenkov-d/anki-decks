# Roadmap

Implementation path from the current Python scaffold to a redistributable hierarchical Anki deck (EN lemmas, RU learner-facing content, A1–C2).

Sources of truth for decisions so far:

- Product constraints: `openspec/config.yaml`
- Wordlist research: `research/2026-12-09-open-en-core-wordlists/brief.md`
- Shipped behavior today: `openspec/specs/cli/spec.md` (minimal CLI only)

Each phase should land as one or more small OpenSpec changes (propose → apply → PR → archive). Prefer stdlib; justify every new dependency in that change’s `design.md`.

```text
  DONE          NEXT                                              LATER
  --------      -----------------------------------------------   --------------------
  scaffold      spine → enrich → cards → .apkg → CLI pipeline     MWU, audio, QA polish
  research      license/NOTICE                                    CI, AnkiWeb publish
```

## Done

| Item                                                  | Status |
| ----------------------------------------------------- | ------ |
| OpenSpec + project context                            | Done   |
| Open EN core wordlist research (spine recommendation) | Done   |
| `uv` package, `src/anki_decks`, Ruff / ty / pytest    | Done   |
| Minimal `anki-decks` CLI (`--help`, bare exit 0)      | Done   |

## Phase 0 — Lock product decisions (docs / OpenSpec context)

**Goal:** Align written constraints with research so later changes do not re-litigate the spine.

- Update OpenSpec context: primary **CEFR spine = CEFR-J + Octanove (A1–C2)**; **LexiCore-5000 = optional A1–C1 overlay** (rank / Oxford-likeness), not the sole spine (LexiCore stops at C1).
- Record packaging decision: **one hierarchical deck** (root → CEFR subdecks A1…C2).
- Record non-commercial intent and that license composition (BY / BY-SA layers, NOTICE) is a first-class deliverable.
- Out of scope here: code.

**Exit:** Context/docs match the research recommendation; no code required.

## Phase 1 — CEFR spine ingest

**Goal:** Deterministic local inventory of headwords A1–C2 with POS and level.

- Fetch/pin CEFR-J + Octanove (or the cleaned HF merge) with version + checksums.
- Normalize to an internal row model: lemma, POS, CEFR band, provenance.
- Optional join to LexiCore on lemma for selection rank / coverage stats (do not drop C2-only rows).
- Prefer CEFR-J/Octanove POS; do not ship LexiCore POS as card metadata.
- CLI: e.g. `anki-decks spine build` (or equivalent) writing a versioned artifact under a data/cache path.
- Tests: golden fixtures on a tiny slice; checksum / schema checks.

**Exit:** Reproducible spine table covering A1–C2; no Anki output yet.

## Phase 2 — Enrichment (forms, RU gloss, examples)

**Goal:** Attach day-one card fields without inventing a closed dictionary product yet.

Card fields required by product context:

- L2 lemma (+ gender/POS where applicable)
- Inflectional forms
- Example sentence(s)
- RU translation / gloss

Suggested sources (from research):

| Field              | Source direction                                |
| ------------------ | ----------------------------------------------- |
| Forms / morphology | Wiktionary / kaikki (license-aware)             |
| RU gloss           | FreeDict eng-rus and/or Wiktionary translations |
| Examples           | Tatoeba EN–RU with attribution filters          |

Design constraints:

- Keep **spine vs enrichment** files separable for ShareAlike / attribution.
- Ship a `NOTICE` / attribution plan; do not redistribute Oxford or LexiDeck paid content.
- Start with heuristic matching (lemma + POS); defer sense-perfect gloss QA.
- Optional later: EFLLex as A1–C1 difficulty signal (NC OK given non-commercial intent).

**Exit:** Enriched table (or layered artifacts) for a pilot band (e.g. A1 or a fixed N lemmas) with tests on fixtures—not full corpus polish.

## Phase 3 — Card / note model

**Goal:** Stable Anki note type and field mapping independent of packer details.

- Define note fields and templates (front/back, optional extra for forms/examples).
- Mapping rules from enriched rows → notes (one note per lemma×POS or per lemma—**decide in the change**).
- No audio in v1 unless an open, attributable source is explicitly adopted.

**Exit:** Spec’d note model + unit tests for mapping; still may write JSON/CSV “notes” before `.apkg`.

## Phase 4 — Pack `.apkg` (hierarchical deck)

**Goal:** Importable Anki package.

- Choose packing approach in `design.md` (prefer minimal dependency; justify genanki or alternative).
- One root deck with CEFR subdecks A1…C2.
- Embed or accompany license/attribution artifacts as decided in Phase 0/2.
- Smoke test: build a tiny `.apkg` from fixtures; optional manual import check documented in README.

**Exit:** `anki-decks build` (name TBD) produces a valid small deck from fixtures.

## Phase 5 — End-to-end CLI pipeline

**Goal:** Operator-friendly path from pinned sources → deck.

- Wire subcommands: fetch/build spine → enrich → pack (or a single `build` with staged caches).
- Document commands in README; keep offline-friendly where sources are already cached.
- Full verify: ruff, ty, pytest on the pipeline with fixtures (no live network in CI tests).

**Exit:** Documented CLI path that rebuilds a fixture deck deterministically.

## Phase 6 — Scale & quality bar

**Goal:** Move from pilot slice to full A1–C2 inventory with acceptable noise controls.

- Run full spine + enrichment; track coverage gaps (missing gloss / example / forms).
- Filters for Tatoeba (length, language tags, lemma presence).
- Basic QA reports (counts per CEFR band, % enriched).
- Decide gloss quality bar (manual sample / automated heuristics)—no LLM stack unless a change adopts it.

**Exit:** Full-deck build with published coverage stats and known limitations.

## Explicitly later (not blocking v1 deck)

- Multiword / phrasal verb module
- Audio
- Topic / sense taxonomy beyond POS
- AnkiWeb publishing workflow
- CI beyond local verify
- Commercial redistribution (would re-open NC/SA choices)

## Suggested OpenSpec change sequence

Small, reviewable names (adjust as needed):

1. `align-openspec-spine-context` — Phase 0
2. `add-cefr-spine-ingest` — Phase 1
3. `add-enrichment-pipeline` — Phase 2 (may split: forms / gloss / examples)
4. `define-anki-note-model` — Phase 3
5. `add-apkg-packer` — Phase 4
6. `wire-cli-build-pipeline` — Phase 5
7. `scale-full-cefr-deck` — Phase 6

## Resolved decisions (was: open questions)

Settled in shipped / in-flight OpenSpec changes — do not re-litigate in Phase 4–6 unless a superseding change explicitly reopens them.

1. **Note identity = lemma-only** (not lemma×POS).  
   Locked in `define-anki-note-model` (Phase 3): one note per lemma; multi-POS glosses concat as `{pos}: {gloss}`; `cefr` = min band among glossed rows. Sense noise accepted for textbook density.

2. **Accept ShareAlike on the enrichment / published deck stack.**  
   Locked in `add-enrichment-pipeline` (Phase 2): FreeDict glosses are CC BY-SA 3.0; Octanove on the spine is already CC BY-SA 4.0. Non-SA authored-gloss alternative rejected. Keep spine vs enrichment file-separable; co-ship `NOTICE`. Tatoeba examples (when real dump lands) are CC BY 2.0 FR — not SA, but still attribution.

3. **Pin raw OLP CSVs (CEFR-J 1.5 + Octanove C1/C2), not the HF merge.**  
   Locked in `add-cefr-spine-ingest` (Phase 1): commit-pinned URLs + sha256 in `src/anki_decks/spine/pins.json`. HF `w3nabil/english-cefr-wordlist` rejected (opaque highest-CEFR dedup, weaker provenance).

4. **LexiCore overlay is not required for v1.**  
   Product/`openspec/config.yaml`: optional A1–C1 left-join for rank / Oxford-likeness / coverage stats only — never membership filter, never card POS. Spine + enrichment changes deferred it; Phase 4–6 may ship the full deck without LexiCore. If added later, stats/rank columns only.
