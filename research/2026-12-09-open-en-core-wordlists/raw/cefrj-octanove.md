# CEFR-J Vocabulary Profile + Octanove C1/C2 (Open Language Profiles)

- URL: https://github.com/openlanguageprofiles/olp-en-cefrj
- Accessed: 2026-12-09
- Published: CEFR-J Wordlist v1.5 (retrieved by OLP 2020-01-20); Octanove C1/C2 v1.0 (date unknown)

## Key excerpts

> CEFR-J vocabulary and grammar profile datasets can be used for research and commercial purposes with no charge, provided that you cite the dataset properly. The copyright belongs to Tono Laboratory at TUFS.

> The Octanove Vocabulary Profile for C1/C2 levels can be used under a Creative Commons Attribution-ShareAlike 4.0 International License.

CEFR-J CSV columns: `headword`, `pos`, `CEFR`, `CoreInventory 1`, `CoreInventory 2`, `Threshold`.

Local count of CEFR-J rows by level (CSV mirror, header excluded): A1 1,164 · A2 1,411 · B1 2,446 · B2 2,778 (≈7,799 headword×POS rows). Official NWLC summary cites ~7,815 headwords A1–B2.

Octanove CSV columns: `headword`, `pos`, `CEFR`, `notes`. ~2,143 data rows; roughly ~1.1k C1 and ~1.0k C2 in the mirror.

Merged HF dataset `w3nabil/english-cefr-wordlist`: 9,984 rows, A1–C2, columns `word`/`type`/`CEFR`; dedup keeps **highest** CEFR when duplicates collide; no inflections; source attribution still required.

## Notes

Closest open substitute for Oxford-style CEFR tagging with POS and full A1–C2 via Octanove. Not a curated “core 3000/5000” with equal bands; uneven level sizes; CEFR-J license is citation-based (not a standard CC deed on the CEFR-J portion). No Russian, examples, topics, or irregular-verb metadata in the vocabulary CSVs.
