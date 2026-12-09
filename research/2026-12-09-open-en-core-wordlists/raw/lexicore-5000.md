# LexiCore-5000 (X-Trivle/LexiCore)

- URL: https://github.com/X-Trivle/LexiCore
- Accessed: 2026-12-09
- Published: date unknown (NOTICE © 2026; release referenced as v1.0.0)

## Key excerpts

> LexiCore-5000 — an open, evidence-ranked English core vocabulary list (A1–C1), counted over 13.6B words in five corpora. Dataset + stdlib Python tooling + full provenance. CC BY 4.0.

> Headwords: **5,000**, unique, single-token, lower-case. Levels: A1 1,000 · A2 1,000 · B1 1,000 · B2 1,000 · C1 1,000. vs Oxford 5000 (comparison only): 3,526 shared (70.5% of LexiCore), Jaccard 0.5508.

> Level provenance: CEFR-J v1.5 → 3,898 · Octanove C1/C2 → 665 · multinomial-logit model → 437.

Canonical CSV columns (`docs/DATA_DICTIONARY.md`): `rank_global`, `rank_in_level`, `word`, `pos`, `cefr_level`, `cefr_source`, `confidence`, `n_sources`, `total_count`, recency shares (empty in v1.0.0), `wordfreq_zipf_2021_baseline`.

> `pos` … dictionary-lookup guess — **unreliable** (KI-3). Counts: noun 3,598 · adjective 545 · verb 526 · adverb 241 · other 90.

> no multiword units … by design.

Derived: `surface_to_lemma.csv.gz` — 283,502 surface forms → lemma (useful for inflection matching; not a pedagogical irregular-verb table).

Companion product LexiDeck Multilingual (paid; free 50-word sample): ~5,700 words A1–C1, 5 rotating examples/word, RU among 12 languages. NOTICE §3: LexiDeck assets/translations/audio are **not** part of the open CC BY 4.0 grant.

NOTICE: Oxford 5000 used for comparison only — **not licensed for redistribution**.

## Notes

Strongest Oxford-5000-like open core list for this project: fixed 5k quota, CEFR bands, CSV/JSON, frequency evidence, explicit license. Gaps vs project card model: no RU glosses, no example sentences, POS unreliable, no C2, no topics/themes, no irregular-verb flags, multiwords excluded. Enrichment required for Anki “day one” card content.
