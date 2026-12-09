---
name: research
description: Plan web queries, gather sources, and write a cited research brief with comparison tables and trade-offs. Use when researching a topic, comparing options, gathering sources, writing a research brief, or when the user says /research.
---

# Research

Structured web research with saved artifacts and citations. Prefer primary/official sources; never invent URLs or specs.

## Workflow

### 1. Plan queries

Split the question into **3–7** focused sub-queries. Pick relevant axes from:

- Official docs / specs
- Benchmarks / control metrics
- Real-world issues / failure modes
- Pricing / limits / quotas
- Comparison across options
- Conclusions
- Recommendations

List the planned queries briefly before searching.

### 2. Search the web

Use `WebSearch` and `WebFetch` (and `XSearch` when social signal helps). Follow real URLs from search results only.

Не пытайтесь угадывать URL-адреса или спецификации. Явно отмечайте противоречивые или устаревшие данные.

### 3. Save artifacts

Create `research/YYYY-MM-DD-<slug>/` containing:

- `raw/<source-name>.md`: Key excerpts, specs, and quotes from each major source.
- `sources.md`: Numbered list of every URL consulted with publication date.
- `brief.md`: Structured report with:
  - **Executive Summary & Recommendation**
  - **Comparison Table** (across shared criteria)
  - **Key Findings** (every claim cited with `[1]`, `[2]`, etc. matching `sources.md`)
  - **Trade-offs & Open Questions**

Use today's date and a short kebab-case slug from the topic.

### 4. Write the brief

Cite every substantive claim with `[n]` matching `sources.md`. Flag conflicts and stale data in Key Findings or Trade-offs. If a comparison does not apply, keep the Comparison Table section and note why.

## File templates

### `sources.md`

```markdown
# Sources

1. [Title](https://example.com/page) — YYYY-MM-DD (or "date unknown")
2. ...
```

### `raw/<source-name>.md`

```markdown
# <Source title>

- URL: <exact URL>
- Accessed: YYYY-MM-DD
- Published: YYYY-MM-DD (or "date unknown")

## Key excerpts

> Quote or paraphrase with enough context.

## Notes

Credibility, scope, caveats.
```

### `brief.md`

```markdown
# <Topic>

## Executive Summary & Recommendation

[1–3 paragraphs + clear recommendation]

## Comparison Table

| Criterion | Option A | Option B | ... |
| --------- | -------- | -------- | --- |
| ...       | ... [n]  | ... [n]  |     |

## Key Findings

- Finding with citation [1]
- Conflicting or outdated claim called out explicitly [2][3]

## Trade-offs & Open Questions

- Trade-off or unresolved question
```

## Done when

- [ ] 3–7 planned sub-queries executed via web tools
- [ ] `sources.md` lists every consulted URL with dates
- [ ] Major sources have `raw/*.md` excerpts
- [ ] `brief.md` has all four sections; claims cited; conflicts/staleness marked
