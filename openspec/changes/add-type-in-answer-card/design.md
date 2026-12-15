# Technical Design: Add type-in-the-answer production card

- **Status:** In Review
- **Target Release:** next PR after FreeDict gloss-selection archive (or parallel if that change already on main)

---

## Part 1: Feature Architecture (FeatureRange)

### 1. Heilmeier Catechism & Problem Context

1. **What are we trying to do?** Ship a second Anki card template per lemma so learners can type the English word from a RU gloss prompt, alongside the existing recognition card.
2. **How is it done today, and what are the limits of current practice?** One template (`TEMPLATE_NAME="Card"`, `FRONT_TEMPLATE="{{lemma}}"`, single back). `note_type.json` keys are exactly `name`, `fields`, `front`, `back`. Pack builds one `template(...)` and one card per note.
3. **What is new in our approach and why do we think it will succeed?** Native Anki multi-template notetype + `{{type:lemma}}` on Production; same seven fields and CEFR routing; bump notetype name/id like the v1→v2 gender drop.
4. **Who cares? If we are successful, what difference will it make?** Redistributable `.apkg` includes production typing without DIY template forks; recognition unchanged.
5. **What are the risks?** Sibling study load depends on Anki bury settings (2× when bury off; Production delayed when bury on)—document both; multi-POS / slash-lemma prompts are common and noisy (accepted for v1; README limitation); `{{type:lemma}}` compares against the stored lowercased lemma (exact/whitespace-sensitive per Anki); operators with stale v2 `note_type.json` fail until notes rebuild; v2→v3 reimport creates parallel notes (new `NOTE_TYPE_ID`) unless old notetype notes are deleted first.
6. **How much will it cost?** No new deps or pins; pack emits more card rows; fixture/test churn only.
7. **How long will it take?** One small PR (notes constants + writer, pack validation/build, tests, README).
8. **What are the mid-term and final "exams" to check for success?** `uv run ruff check` / `ruff format --check`, `uv run ty check`, `uv run pytest`; `note_type.json` has two templates; packed notetype `anki_decks_en_ru_v3` with 2N cards for N notes.

### 2. System Architecture & Component Interaction

```text
  notes build (unchanged CSV collapse)
       |
       +--> notes.csv (7 fields, unchanged)
       +--> note_type.json
       |      name: anki_decks_en_ru_v3
       |      fields: [lemma, pos, gloss_ru, example_en, example_ru, forms, cefr]
       |      templates: [Recognition, Production]
       +--> manifest.json (notes.v2, note_type_name=v3)
       |
       v
  pack build
       |
       +--> notetype id ...003, templates id 1+2
       +--> 1 note / lemma → 2 cards in English CEFR::<cefr>
       +--> deck.apkg + NOTICE + pack.v1 manifest
```

- **Component Responsibilities:** Notes owns template string constants, `CARD_TEMPLATES` (writer/validator oracle), notetype name, and `note_type.json` shape. Pack owns numeric Anki ids and validates `note_type.json` against notes constants, then builds genanki2 notetype with two templates.
- **Protocol & API Contracts:** `note_type.json` keys exactly `name`, `fields`, `templates`. Each templates element keys exactly `name`, `front`, `back`. Order locked: Recognition then Production. `notes.v2` schema_version unchanged (CSV/manifest key set unchanged; only `note_type_name` value → v3; dual-template shape is enforced by pack validation, not by a schema bump). `pack.v1` unchanged (no `card_count`). No new third-party dependencies (genanki2 already present).

### 3. Decisions & Trade-offs Weighed

- **Decision 1: Sibling cards in same CEFR subdeck**
  - **Rationale:** Operator explore choice A; preserves product hierarchy contract.
  - **Trade-off:** With sibling bury off, both cards can enter the queue (~2×). With bury on (common Anki defaults), reviewing Recognition can bury Production for the day—Production is delayed sibling practice, not guaranteed same-day dual drill. Suspend/filter Production remains available. Separate CEFR::Production branches would not escape note-scoped sibling bury.
  - **Alternatives Considered:** Separate Production branches (rejected).

- **Decision 2: Type English `lemma`; prompt `pos` + `gloss_ru`; full Production back**
  - **Rationale:** Operator explore locks.
  - **Trade-off:** Multi-POS concat (`noun, verb` + `noun: …; verb: …`) and slash lemmas are common on the product corpus, not rare edges—Production front stays noisy for v1. Typed answer MUST match the stored lowercased `lemma` field (Anki type-compare against field value).
  - **Alternatives Considered:** Type gloss_ru; gloss-only prompt; minimal back; `type_prompt` field (rejected for v1).

- **Decision 3: `note_type.json` uses `templates` array (drop top-level `front`/`back`)**
  - **Rationale:** Exactly two named cards; fails closed on stale v2 single-template artifacts.
  - **Trade-off:** Breaking artifact shape; requires notes rebuild before pack.
  - **Alternatives Considered:** Add `front2`/`back2` while keeping `front`/`back` (rejected — ambiguous).

- **Decision 4: Keep `notes.v2`; bump only Anki notetype name to `…_v3` + new `NOTE_TYPE_ID`**
  - **Rationale:** CSV columns and manifest key set unchanged; pack fail-closed validation is the dual-template signal (not a schema-version bump).
  - **Trade-off:** Schema version alone does not advertise dual templates—operators must rebuild notes and read pack errors.
  - **Alternatives Considered:** `notes.v3` solely for artifact-shape churn (rejected as unnecessary).

- **Decision 5: Numeric ids + v2→v3 import cleanup**
  - **Rationale:** `NOTE_TYPE_ID = 1_765_324_800_003`; Recognition template id `1`, Production id `2`; field ids 1–7 unchanged (`FIELD_IDS` as today). Same pattern as prior notetype bumps.
  - **Trade-off:** New guids vs v2 packs; reimport into a collection that still has v2 notes creates a **second** notetype + parallel notes (does not update-by-guid across ids). README MUST instruct: delete `anki_decks_en_ru_v2` notes/notetype (or use a fresh profile) before treating v3 as the sole deck. Same-id v3→v3 rebuilds still update by guid.
  - **Alternatives Considered:** Reuse v2 notetype id + additive template (rejected for v1—unverified Anki update path; see proposal Alt 8).

---

## Detailed Implementation Plan

### 4. Target Scope & File Boundary Allowlist

- **New Files to Create:** (none)
- **Existing Files to Modify:**
  - `src/anki_decks/notes/model.py` — `NOTE_TYPE_NAME`, Recognition/Production string constants, `CARD_TEMPLATES`
  - `src/anki_decks/notes/map.py` — write `note_type.json` with `templates` array
  - `src/anki_decks/notes/__init__.py` — hard-remove `FRONT_TEMPLATE`/`BACK_TEMPLATE`; export new constants
  - `src/anki_decks/pack/model.py` — `NOTE_TYPE_ID`, `TEMPLATE_IDS` keyed by notes name constants
  - `src/anki_decks/pack/build.py` — `load_note_type` + `build_notetype` for two templates; reject legacy `front`/`back`
  - `tests/test_notes_build.py`, `tests/test_pack_build.py`, `tests/test_cli.py` — name/shape/card-count/import assertions (and any import of removed `FRONT_TEMPLATE`/`BACK_TEMPLATE`)
  - `tests/test_notes_map.py`, `tests/test_pipeline_build.py` — only if imports break or assertions reference v2 / single-template shape; otherwise no intentional edits
  - `tests/fixtures/**` only if any checked-in `note_type.json` exists (prefer tests that write from constants)
  - `README.md` — replace the `anki_decks_en_ru_v2` notes blurb (~line 44) with v3 + Recognition/Production siblings + v2→v3 delete-before-import; document multi-POS / lowercase type-in / sibling bury in Known limitations if not already covered by that blurb
- **Explicitly Prohibited Files:**
  - `src/anki_decks/spine/**`, `src/anki_decks/enrichment/**`, `src/anki_decks/qa/**`
  - `NOTICE` / pin data
  - `openspec/specs/**` living specs (sync on archive)
  - New dependencies in `pyproject.toml`
  - `pack.v1` / `notes.v2` schema version bumps

### 5. Step-by-Step Execution Logic

#### Step 0: Notes template constants

In `src/anki_decks/notes/model.py` set exactly:

```python
NOTE_TYPE_NAME = "anki_decks_en_ru_v3"

RECOGNITION_TEMPLATE_NAME = "Recognition"
RECOGNITION_FRONT_TEMPLATE = "{{lemma}}"
RECOGNITION_BACK_TEMPLATE = (
    "{{pos}}<br>\n{{gloss_ru}}<br>\n{{forms}}<br>\n{{example_en}}<br>\n{{example_ru}}"
)

PRODUCTION_TEMPLATE_NAME = "Production"
PRODUCTION_FRONT_TEMPLATE = "{{pos}}<br>\n{{gloss_ru}}<br>\n{{type:lemma}}"
PRODUCTION_BACK_TEMPLATE = (
    "{{FrontSide}}\n<hr id=answer>\n{{lemma}}<br>\n{{forms}}<br>\n"
    "{{example_en}}<br>\n{{example_ru}}"
)

CARD_TEMPLATES: tuple[dict[str, str], ...] = (
    {
        "name": RECOGNITION_TEMPLATE_NAME,
        "front": RECOGNITION_FRONT_TEMPLATE,
        "back": RECOGNITION_BACK_TEMPLATE,
    },
    {
        "name": PRODUCTION_TEMPLATE_NAME,
        "front": PRODUCTION_FRONT_TEMPLATE,
        "back": PRODUCTION_BACK_TEMPLATE,
    },
)
```

Hard-remove `FRONT_TEMPLATE` / `BACK_TEMPLATE` (update all imports/call sites; no soft aliases). Keep `SCHEMA_VERSION = "notes.v2"` and `NOTE_FIELDS` unchanged (`lemma`…`cefr` as today).

Update `src/anki_decks/notes/__init__.py`: hard-remove `FRONT_TEMPLATE`/`BACK_TEMPLATE`; export `NOTE_TYPE_NAME`, `NOTE_FIELDS`, Recognition/Production name+front+back constants, and `CARD_TEMPLATES` (matching imports from `model`).

Verify: extend `tests/test_notes_build.py` (or add assertions there) so importing `anki_decks.notes` exposes `NOTE_TYPE_NAME` and Recognition/Production front/back strings equal to the locked HTML above; no ad-hoc one-liner outside pytest.

#### Step 1: Write `note_type.json` from `CARD_TEMPLATES`

In `map.py` `write_artifacts` (or equivalent), replace the note_type dict with:

```python
note_type = {
    "name": NOTE_TYPE_NAME,
    "fields": list(NOTE_FIELDS),
    "templates": [dict(t) for t in CARD_TEMPLATES],
}
```

Keep `json.dump(..., indent=2, sort_keys=True)` + trailing `\n`. Manifest still uses `SCHEMA_VERSION` and `note_type_name=NOTE_TYPE_NAME` (now v3). Do not add new manifest keys.

Update notes tests that assert `front`/`back` keys or `anki_decks_en_ru_v2` to the new shape/name and both template strings.

Verify: `uv run pytest tests/test_notes_build.py tests/test_notes_map.py -q`

#### Step 2: Pack ids + validation + dual templates

In `src/anki_decks/pack/model.py` set exactly:

```python
from anki_decks.notes.model import (
    PRODUCTION_TEMPLATE_NAME,
    RECOGNITION_TEMPLATE_NAME,
)

NOTE_TYPE_ID = 1_765_324_800_003
TEMPLATE_IDS: dict[str, int] = {
    RECOGNITION_TEMPLATE_NAME: 1,
    PRODUCTION_TEMPLATE_NAME: 2,
}
```

Delete single `TEMPLATE_ID` / `TEMPLATE_NAME`. Keep `FIELD_IDS` unchanged. Do **not** duplicate template name string literals in pack—keys MUST be the notes name constants.

In `pack/build.py` import from `anki_decks.notes` exactly: `NOTE_TYPE_NAME`, `NOTE_FIELDS`, `CARD_TEMPLATES` (plus any notes errors already imported). Drop `FRONT_TEMPLATE` / `BACK_TEMPLATE`.

In `load_note_type` (reuse today’s required/extra helpers; extras-first as in living `pack/build.py`):

1. Required keys exactly `("name", "fields", "templates")`; other keys → `SchemaError` via the existing `extra key(s):` helper; missing → `missing key(s):` helper. Legacy `{name,fields,front,back}` and hybrids with leftover `front`/`back` therefore fail closed (implementer test: `pytest.raises(SchemaError)` on legacy object—message prefix may be `extra key(s):` under extras-first).
2. `name` MUST equal `NOTE_TYPE_NAME` (`anki_decks_en_ru_v3`).
3. `fields` MUST equal `list(NOTE_FIELDS)`.
4. If `templates` is not a `list` or `len(templates) != 2`, raise  
   `SchemaError("invalid note_type.json: templates must be a list of length 2")`.
5. For `i, expected in enumerate(CARD_TEMPLATES)`: `templates[i]` MUST be a dict with exactly keys `name`,`front`,`back` equal to `expected`; else raise `SchemaError` whose message starts with `invalid note_type.json: templates`.

In `build_notetype(note_type: dict)`:

```python
fields = [field(name, id=FIELD_IDS[name]) for name in NOTE_FIELDS]
tmpls = [
    template(
        t["name"],
        t["front"],
        t["back"],
        id=TEMPLATE_IDS[t["name"]],
    )
    for t in note_type["templates"]
]
return notetype(
    note_type["name"],
    fields,
    tmpls,
    id=NOTE_TYPE_ID,
    sort_field="lemma",
)
```

`build_pack` note/deck loop stays the same (one `note(...)` per retained row). genanki2 creates one card per notetype template (card fan-out = `len(templates)`); do not manually invent cards or deck branches. Contract proof is pytest only.

Locked test pins in `tests/test_pack_build.py` (adapt existing round-trip / hello / zero-notes / wrong-name tests):

- After successful pack with `note_count > 0`: `len(coll.cards) == 2 * note_count`; for `hello`, `len(hello_cards) == 2`; both cards’ decks `English CEFR::<cefr>` of the note.
- Notetype: `len(nt.templates) == 2`; `[t.name for t in nt.templates] == ["Recognition", "Production"]`; q/a HTML equal to `CARD_TEMPLATES` fronts/backs; notetype id / name v3.
- Zero-notes pack: same two-template name/HTML checks (not merely `any(n.name == NOTE_TYPE_NAME)`).
- Legacy failure: write `{name, fields, front, back}` → `pytest.raises(SchemaError)` (API-level).
- `test_wrong_note_type_name`: fixture MUST be valid v3 shape (`templates` from `CARD_TEMPLATES`) with only `name` wrong, so validation reaches the name check.

Verify: `uv run pytest tests/test_pack_build.py tests/test_pipeline_build.py tests/test_cli.py -q`

#### Step 3: README

Replace the notes blurb that currently names `anki_decks_en_ru_v2` (`README.md` ~line 44) with `anki_decks_en_ru_v3`, Recognition (lemma → gloss) + Production (pos+gloss → type lemma) siblings in the same CEFR subdeck, rebuild notes→pack after upgrade, and **delete old v2 notes/notetype (or use a fresh profile) before importing v3** if a collection already has v2. In Known limitations (or that blurb): multi-POS/slash Production prompts are common and noisy; typed answer matches lowercased stored lemma; Anki sibling bury may delay Production.

Verify: wording matches shipped constants (no stale v2 as the product notetype).

#### Step 4: Full gate

Run the commands in §6. Optional: `openspec validate add-type-in-answer-card` after planning artifacts exist.

### 6. Verification Commands & Regression Tests

```bash
uv run ruff check src tests
uv run ruff format --check src tests
uv run ty check
uv run pytest -q
```

Success criteria locked by specs:

- `note_type.json` keys `name`, `fields`, `templates`; name `anki_decks_en_ru_v3`; fields `[lemma, pos, gloss_ru, example_en, example_ru, forms, cefr]`
- Recognition / Production HTML strings byte-equal to constants above
- Packed notetype id `1_765_324_800_003` has two templates (ids 1 and 2); retained N notes → 2N cards in matching CEFR subdecks
- Legacy single-template `note_type.json` fails pack with extras `SchemaError`
- Guid still `guid_for(NOTE_TYPE_ID, lemma)` with new `NOTE_TYPE_ID` (stable across same-id rebuilds; not continuous with v2 guids)
