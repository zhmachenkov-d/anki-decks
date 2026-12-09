# Open English core wordlists (Oxford 3000/5000 analogues) for Anki + RU

## Executive Summary & Recommendation

**Project constraints (confirmed):** decks must cover **C1–C2** (hence full A1–C2 inventory); **no commercial use** planned.

Oxford 3000/5000 remain the pedagogical reference for CEFR-banded English core vocabulary, but they are **not open for redistribution** into shared Anki decks [14][15][16][3]. **LexiCore-5000** is the closest Oxford-5000-shaped open artefact (5,000 headwords, equal A1–C1 quotas, CSV/JSON, **CC BY 4.0**, ~70% headword overlap with Oxford 5000) [1][2][3][4] — but it **stops at C1**, so it cannot be the sole spine under the C1–C2 requirement [1][2].

**None** of the open core lists ship the project’s day-one Anki payload (lemma + reliable POS + inflectional forms + example sentences + Russian gloss) in one package [1][5][9][12]. Plan a **two-layer pipeline**: (1) open CEFR core selection A1–C2 → (2) enrichment from Wiktionary/FreeDict (RU + forms) and Tatoeba (examples), with attribution.

**Recommendation for `anki-decks`:**

1. **Primary spine (A1–C2):** CEFR-J v1.5 + Octanove C1/C2 (cite TUFS; Octanove **CC BY-SA 4.0**), or the cleaned HF merge (~9.9k rows, POS + CEFR) [5][6][7][8]. This is the only reviewed open path that includes **C2**.
2. **LexiCore-5000 as A1–C1 overlay (optional but useful):** join on lemma for selection rank / Oxford-likeness / frequency evidence where LexiCore has the word; do not drop C2-only Octanove rows [1][3].
3. **Packaging:** export **one hierarchical Anki deck** (root → subdecks by CEFR level A1…C2), not separate decks per band.
4. **Do not** redistribute Oxford lists or LexiDeck’s paid translations/audio as project data [3][15][25].
5. **RU + examples:** FreeDict eng-rus / kaikki Wiktionary (BY-SA) + Tatoeba EN–RU pairs (CC BY 2.0 FR); keep licenses separable and attribute [17][20][22][23]. Expect ShareAlike on enrichment layers.
6. **EFLLex (optional):** allowed under non-commercial intent (**CC BY-NC-SA 4.0**) as an A1–C1 frequency/difficulty signal — not as the CEFR spine (no C2; SA on derivatives) [12][13][28].
7. **NGSL/NAWL:** useful frequency/academic modules or coverage checks (CC BY-SA 4.0), not CEFR replacements [9][10].

## Comparison Table

| Criterion               | LexiCore-5000                                        | CEFR-J + Octanove (OLP / HF merge)                                              | NGSL 1.2 (+NAWL)                               | EFLLex                                           | Oxford 3000/5000                               |
| ----------------------- | ---------------------------------------------------- | ------------------------------------------------------------------------------- | ---------------------------------------------- | ------------------------------------------------ | ---------------------------------------------- |
| Size / shape            | 5,000 lemmas; 1k×A1–C1 [1]                           | ~7.8k A1–B2 + ~2.1k C1–C2 rows; HF merge 9,984 [6][7][8][30]                    | 2,809 general (+ academic NAWL etc.) [9]       | 15,280 lemmas w/ level freqs [13]                | ~3k / ~5k branded teaching lists [14]          |
| CEFR levels             | A1–C1; **no C2** [1][2]                              | A1–C2 (Octanove adds C1/C2) [5][7]                                              | **No CEFR bands** [9]                          | A1–C1 freqs; **no C2** [12]                      | 3000: A1–B2; 5000 adds B2–C1 [14]              |
| POS                     | Yes, but marked unreliable [2]                       | Yes (`pos` / `type`) [6][8]                                                     | Via learning dictionary / lemmatized files [9] | Yes (NLP4J tags) [13]                            | On OUP site (not open bulk) [14]               |
| Topics / themes         | No [2]                                               | CoreInventory/Threshold cols exist on CEFR-J but sparse; not topic taxonomy [6] | No in core list [9]                            | No [12]                                          | Pedagogical site metadata [14]                 |
| Irregular verbs / forms | Derived `surface_to_lemma` only; no irr. flag [2]    | Headwords only [8]                                                              | Lemmatized teaching files [9]                  | Lemmas (+ MWEs) [13]                             | N/A for open reuse                             |
| Examples                | Not in open list; paid LexiDeck has them [1][25]     | No [5]                                                                          | Concordance tools external [9]                 | No [12]                                          | Dictionary site (copyrighted) [15]             |
| Russian translations    | No in open data [1][3]                               | No [5]                                                                          | Easy English defs only [9]                     | No [12]                                          | No open grant [15]                             |
| Machine format          | CSV, JSON, TXT + Python stdlib [1][2]                | CSV (OLP); CSV/JSONL (HF) [5][8]                                                | Spreadsheet downloads [9]                      | TSV/CSV [12]                                     | Web/PDF; scrape = risk [14][15]                |
| Anki fitness (as spine) | Strong A1–C1 overlay; insufficient alone (no C2) [1] | **Preferred** A1–C2 spine; uneven band sizes [8]                                | Medium (freq order, no CEFR) [9]               | Optional A1–C1 freq signal (NC OK here) [13][28] | **Blocked** for redistributable decks [15][16] |
| License                 | **CC BY 4.0** [3]                                    | CEFR-J: free R&C **with citation**; Octanove: **CC BY-SA 4.0** [5]              | **CC BY-SA 4.0** [9]                           | **CC BY-NC-SA 4.0** (badge + mirrors) [13][28]   | OUP proprietary terms [15]                     |
| Oxford-likeness         | Explicit Jaccard/κ vs Oxford 5000 [1]                | Teaching CEFR profile (Asia textbook corpora) [30]                              | Frequency core, different design [9]           | Textbook-graded freqs [12]                       | Reference itself [14]                          |

## Key Findings

### What “Oxford-like” means here

- Oxford 3000/5000 are CEFR-tagged core teaching lists on OUP’s site; they are the comparison target, not an open dataset [14][15].
- LexiCore was built independently and reports 3,526 shared headwords with Oxford 5000 (70.5% of LexiCore) with substantial but imperfect level agreement [1].

### Open CEFR / core lists

- **LexiCore-5000:** 5,000 single-token lemmas; equal A1–C1 bands; ranks by selection score (not pure frequency); CSV schema includes `cefr_source` and corpus counts; POS is a known weak field; recency columns empty in v1.0.0; multiword units excluded by design [1][2][4].
- **CEFR-J v1.5:** ~7.8k headword×POS rows A1–B2 with POS; free for research and commercial use with proper citation (TUFS copyright) [5][6][30].
- **Octanove C1/C2:** ~2.1k rows with POS; CC BY-SA 4.0; extends coverage into C2 [5][7].
- **HF merge (`w3nabil/english-cefr-wordlist`):** cleaned A1–C2 list (~9,984 rows); highest CEFR wins on duplicates — can overstate difficulty for polysemes [8].
- **NGSL 1.2:** 2,809 words, ~92% general-text coverage, lemmatized downloads, CC BY-SA 4.0; no CEFR labels [9][11].
- **EFLLex:** 15k+ lemmas with per-level normalized frequencies A1–C1; pedagogical textbook basis; NC-SA constrains redistribution [12][13][28].
- **English Vocabulary Profile (Cambridge):** interactive A1–C2 reference; not a free bulk open dump for packaging into decks [26][27].

### Fit for Anki conversion (project constraints)

Project cards need English lemma + POS where applicable, inflectional forms, example sentence(s), and RU translation [openspec `config.yaml` context]. Mapping:

| Needed card field        | Available in open core lists?               | Practical open enrichment                                  |
| ------------------------ | ------------------------------------------- | ---------------------------------------------------------- |
| Lemma + CEFR             | LexiCore / CEFR-J+Octanove [1][5]           | —                                                          |
| POS                      | Weak in LexiCore; better in CEFR-J [2][6]   | Wiktionary/kaikki [20]                                     |
| Inflections / irregulars | Partial surface map in LexiCore derived [2] | Wiktionary / morphology tools [20]                         |
| Examples                 | No [1][5]                                   | Tatoeba EN–RU (~536k curated pairs on ManyThings) [22][24] |
| RU gloss                 | No [1][5]                                   | FreeDict eng-rus (~64k) / Wiktionary translations [17][20] |
| Topic / sense notes      | Largely absent [2][6]                       | Manual or later NLP; not day-one                           |

- LexiDeck Multilingual proves the product shape (RU among 12 languages, rotating examples) but its content is **not** licensed via LexiCore’s CC BY grant [3][25].
- OpenRussian dumps are strong for **Russian** declension data under CC BY-SA, but the product is RU-centric, not an EN core list [19].

### Licensing stack (critical for `.apkg` redistribution)

- Prefer combining **CC BY 4.0** (LexiCore) with attribution-only CEFR-J citation and carefully separated BY-SA artefacts (Octanove/NGSL/Wiktionary/FreeDict) [3][5][9][17][20].
- **ShareAlike** on gloss/example layers may force the _enriched_ dataset (or at least those components) to be shared alike if they are adaptations of BY-SA works; keep spine vs enrichment files separable where possible [3].
- **BY-NC-SA** (EFLLex) blocks commercial use and forces SA on derivatives [28].
- AnkiWeb shared decks require rights clearance; Oxford-derived community decks are a copyright risk [16][15].
- Tatoeba requires per-author attribution for redistributed sentences [22][23].

### Extra evaluation axes (from project goals)

Beyond the user’s questions, these matter for `anki-decks`:

1. **Lemma vs sense:** one row per orthographic lemma (LexiCore) vs per POS (CEFR-J) — sense-aware RU glosses need Wiktionary senses [1][6][20].
2. **Multiword / phrasal verbs:** LexiCore excludes MWUs; EFLLex/CEFR-J partially include; Oxford teaching lists include many — plan a later MWU module [1][13][6].
3. **Provenance of CEFR labels:** profile-backed vs model-inferred (437 LexiCore rows) [1][2].
4. **Deterministic rebuild / hashes:** LexiCore ships MANIFEST + SHA256 — good for reproducible packaging [1][3].
5. **Audio:** no open bundled human audio in these lists; LexiDeck audio is proprietary; Tatoeba audio licenses are per-contributor [3][22].

## Trade-offs & Open Questions

- **C2 coverage vs Oxford-shaped 5k (decided toward C2):** LexiCore stops at C1 with balanced bands; CEFR-J+Octanove reaches C2 but with uneven band sizes and BY-SA on the C1/C2 extension — accept uneven sizes as the cost of C2 [1][5][7].
- **POS quality:** prefer CEFR-J/Octanove POS for the spine; LexiCore POS is unreliable (e.g. sample ranks show `at` as `noun`) and should not be shipped as card metadata [2][4][6].
- **License composition:** with non-commercial use, NC on EFLLex is acceptable; BY-SA still applies to Octanove/Wiktionary/FreeDict adaptations. Needs an explicit NOTICE; unresolved whether a single shared `.apkg` must be entirely SA [5][17][28].
- **Gloss quality:** FreeDict/Wiktionary RU may be noisy or sense-mismatched for learner cards; human/AI QA bar not decided.
- **Example selection:** Tatoeba volume is high but error-prone; need a filter (native-tagged, length, lemma match, CEFR-appropriate) [23][24].
- **Irregular verbs / topics:** no open core list reviewed provides a ready pedagogical tag set; either generate from morphology or defer.
- **Commercial intent:** resolved — **non-commercial**; EFLLex may be used as optional enrichment; still verify ShareAlike obligations for FreeDict/Wiktionary if decks are redistributed [13][17][28].
- **Deck packaging (decided):** **one hierarchical Anki deck** covering A1–C2 (e.g. root → CEFR level subdecks), not separate products per band. Spine still CEFR-J+Octanove (± LexiCore ranks on A1–C1); hierarchy is packaging only [5][8].
- **Open question:** accept ShareAlike on the published enrichment database, or generate RU/examples under a non-SA policy (e.g. original glosses) where the CEFR spine already forces BY-SA via Octanove?

---

Artifacts: `sources.md`, `raw/*.md` in this directory. Claims above cite `[n]` matching `sources.md`.
