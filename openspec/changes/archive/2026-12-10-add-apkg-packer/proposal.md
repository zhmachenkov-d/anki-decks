# Proposal: Add apkg packer

- **Author:** agent (Phase 4 from ROADMAP.md; explore decisions 2026-12-10)
- **Date:** 2026-12-10
- **Status:** In Review

## 1. Executive Summary & Problem Statement

Notes artifacts (`notes.csv`, `note_type.json`, templates) already freeze the lemma-only card contract, but nothing packs them into an importable Anki package. Without a hierarchical `.apkg` and a co-shipped NOTICE sidecar, the redistributable product shape from `product` remains unrealized. This change adds a fixture-tested packer on **genanki2**: one root deck with CEFR subdecks A1–C2, stable ids for reimport, `anki-decks pack build`, and NOTICE beside the `.apkg` — no end-to-end pipeline wiring and no audio.

## 2. Six-Lens Shootdown Analysis

- **Contrarian / YAGNI:** Hand-rolling zip+SQLite Anki schema to keep zero runtime deps saves a dependency at the cost of fragile collection format work Anki silently repairs or rejects. Classic genanki still works for simple decks but writes aging schema v11 and is effectively unmaintained. genanki2 is the minimum justified dependency: schema v18, hierarchical `::` decks, and a rebuild/reimport story that matches stable note guids and fixed notetype ids (decks match by name). Wiring spine→enrich→notes→pack in one command is Phase 5; this change only packs existing notes artifacts.
- **Cost, Quota & Token Economics:** Fixture-N only in CI; no network. First runtime dependency (`genanki2` plus transitive pydantic/protobuf/zstandard/etc.) must be pinned via `uv` and justified in `design.md`. Pack is O(notes) over fixture or operator `data/notes/` outputs — not full-corpus polish.
- **UX & Developer Ergonomics:** `anki-decks pack build` parallel to `spine`/`enrich`/`notes` with `--notes-dir` (default `data/notes`) and `--output-dir` (default `data/pack`). Errors name missing `notes.csv` / `note_type.json` / schema mismatches. Bare CLI / help / version / existing subcommands must not regress. README documents optional manual Anki import smoke.
- **Migration & Backward Compatibility:** Notes and upstream layers stay read-only. Pack outputs are new under `data/pack/`. Stable note guids (from lemma) and fixed notetype/field/template ids make reimport update notes rather than duplicate; decks match by name. Field/template contract stays owned by `notes`; packer consumes `note_type.json` and does not redefine templates.
- **Observability & SRE Debuggability:** Pack manifest records schema version, notes directory basename, note counts per CEFR band, root deck name, and apkg basename so empty-band vs missing-input failures are diagnosable without opening the zip by hand.
- **Long-Term Tech Debt:** One thin `pack` package over genanki2 avoids a second note-mapping layer. Risks: genanki2 API churn (pin version); unused-media warnings if NOTICE were embedded as media (avoided by sidecar-only); empty CEFR subdecks must stay explicit so packaging shape does not silently shrink on fixture slices.

## 3. Goals vs. Non-Goals

- **In-Scope Goals:**
  - Add runtime dependency **genanki2** (justified in design) and pack `notes.csv` + `note_type.json` into a valid `.apkg`.
  - One hierarchical deck: root `English CEFR` with subdecks `English CEFR::A1` … `English CEFR::C2`; **always create all six band rows in the `.apkg` file** even when a band has zero notes (Anki import may omit empties; full non-empty product hierarchy is Phase 6).
  - Route each note to the subdeck matching its `cefr` field; fail on unknown/missing CEFR.
  - Stable ids: deterministic note guid from lowercased lemma; fixed project constants for notetype / field / template ids. Deck identity is by name. Reimport updates fields by guid; moving cards across CEFR decks when `cefr` changes is out of scope.
  - Co-ship `NOTICE` as a **sidecar** next to the `.apkg` (identical bytes to `--notice` input, default cwd `NOTICE`); do not embed NOTICE as unused Anki media; redistribute the output directory.
  - CLI: `anki-decks pack build` with `--notes-dir` / `--output-dir` / `--notice`; write `.apkg` + `NOTICE` (+ pack `manifest.json`) under output dir.
  - Smoke tests from notes golden fixtures (read/validate package structure without live Anki); document optional manual import in README.
- **Out-of-Scope Non-Goals:**
  - End-to-end `build` wiring spine→enrich→notes→pack (Phase 5).
  - Audio/media cards; forms/gender population; note-field or template redesign.
  - Full-corpus pack as CI requirement; AnkiWeb publish; CI workflow expansion beyond local verify.
  - Classic genanki or hand-rolled apkg writers.
  - Embedding NOTICE inside the `.apkg` media bag.
  - Re-opening lemma-only identity, ShareAlike enrichment posture, spine pins, or LexiCore overlay.

## 4. Alternatives Weighed

- **Alternative 1:** Hand-roll `.apkg` with stdlib zip+sqlite. - **Rejected by author:** Explore chose not to own Anki collection schema fragility; ROADMAP allows a justified packer dependency.
- **Alternative 2:** Classic genanki (schema v11). - **Rejected by author:** Explore chose genanki2 for maintained schema v18 and clearer rebuild/reimport support.
- **Alternative 3:** Fresh random ids on every pack (no stable guid/notetype ids). - **Rejected by author:** Explore locked stable note guids and fixed notetype/field/template ids so reimport updates existing notes instead of duplicating; decks stay name-stable.
- **Alternative 4:** Embed NOTICE as Anki media inside `.apkg` (alone or plus sidecar). - **Rejected by author:** Explore chose sidecar-only; unused media triggers genanki2 warnings and is hard for operators to discover.
- **Alternative 5:** Create only CEFR subdecks that have notes. - **Rejected by author:** Explore chose always-create A1–C2 **rows in the package file** for deterministic Phase 4 asserts; Anki may drop empties on import; full non-empty redistributable hierarchy is Phase 6.
- **Alternative 6:** CLI named `apkg build` / `deck build` / top-level `build`. - **Rejected by author:** Explore chose `pack build` to mirror existing group+`build` pattern and leave a unified pipeline `build` for Phase 5.
- **Alternative 7:** Root deck name other than `English CEFR`. - **Rejected by author:** Explore locked `English CEFR` as the hierarchical root label.
- **Alternative 8:** Include Phase 5 end-to-end orchestration in this change. - **Rejected by author:** ROADMAP Phase 4 exit is a fixture `.apkg` from notes artifacts; pipeline wiring is Phase 5.

## 5. Affected Capabilities & Specifications

- **New Capabilities:**
  - `pack`: Deterministic packing of notes artifacts into a hierarchical CEFR `.apkg` via genanki2, stable ids, NOTICE sidecar, pack manifest, fixture smoke tests.
- **Modified Capabilities:**
  - `cli`: Add `pack build` subcommand while preserving existing help, version, bare-invocation, `spine`/`enrich`/`notes` behavior.
  - `product`: No requirement text change expected — this change **implements** the existing hierarchical deck + NOTICE co-ship requirements; delta only if packing scenarios need tighter binding (otherwise rely on `pack` + existing `product`).

## 6. Target Impact & File Boundary

- **Affected Services / Modules:** CLI entrypoint; new `pack` package (load notes artifacts, genanki2 notetype/decks/notes, write apkg + NOTICE + manifest); `pyproject.toml` dependency; tests + fixtures; `.gitignore` for pack output; README CLI notes.
- **Estimated File Scope:** `src/anki_decks/cli.py`; new `src/anki_decks/pack/`; `pyproject.toml` / lockfile; `tests/test_pack_*.py` + `tests/fixtures/pack/` (or reuse notes fixtures); `.gitignore`; `README.md` CLI section. No notes/spine/enrichment mapping rewrites, no Phase 5 orchestrator, no `openspec/config.yaml` edits in apply.
