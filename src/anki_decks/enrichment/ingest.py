"""Enrichment ingest: cache, parse, join, and write artifacts."""

from __future__ import annotations

import csv
import hashlib
import io
import json
import os
import re
import tarfile
import xml.etree.ElementTree as ET
from collections.abc import Sequence
from importlib import resources
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import (
    HTTPRedirectHandler,
    Request,
    build_opener,
)

from anki_decks.enrichment.gloss_rank import rank_quotes
from anki_decks.enrichment.model import (
    ALLOWED_HOSTS,
    EXAMPLE_EN_MAX_LEN,
    EXAMPLE_EN_MIN_LEN,
    FORMS_REQUIRED_COLUMNS,
    MAX_DOWNLOAD_BYTES,
    MAX_TEI_ENTRIES,
    NOTICE_TEXT,
    PAIRS_SOURCE,
    POS_ALIASES,
    SCHEMA_VERSION,
    SPINE_REQUIRED_COLUMNS,
    TEI_NS,
    ChecksumError,
    EnrichBuildResult,
    ExampleRow,
    FetchError,
    FormRow,
    GlossRow,
    MissingSourceError,
    Pin,
    SchemaError,
)


def load_pins() -> list[Pin]:
    pins_resource = resources.files("anki_decks.enrichment").joinpath("pins.json")
    payload = json.loads(pins_resource.read_text(encoding="utf-8"))
    return [
        Pin(
            id=entry["id"],
            filename=entry["filename"],
            url=entry["url"],
            sha256=entry["sha256"],
            license=entry["license"],
            attribution=entry["attribution"],
        )
        for entry in payload["pins"]
    ]


def _cache_target(pin: Pin, cache_dir: Path) -> Path:
    if Path(pin.filename).name != pin.filename or pin.filename in ("", ".", ".."):
        raise SchemaError(f"unsafe pin filename: {pin.filename}")
    return cache_dir / pin.filename


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as f:
        while True:
            chunk = f.read(65536)
            if not chunk:
                break
            digest.update(chunk)
    return digest.hexdigest()


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _download(pin: Pin) -> bytes:
    parsed = urlparse(pin.url)
    if parsed.scheme != "https" or parsed.hostname not in ALLOWED_HOSTS:
        raise FetchError(
            f"failed to download pin {pin.id} from {pin.url}: url not allowlisted"
        )

    class _NoRedirect(HTTPRedirectHandler):
        def redirect_request(self, req, fp, code, msg, headers, newurl):  # noqa: ANN001
            raise FetchError(
                f"failed to download pin {pin.id} from {pin.url}: redirect not allowed"
            )

    opener = build_opener(_NoRedirect)
    request = Request(pin.url)
    try:
        with opener.open(request, timeout=600) as response:
            chunks: list[bytes] = []
            total = 0
            while True:
                chunk = response.read(65536)
                if not chunk:
                    break
                total += len(chunk)
                if total > MAX_DOWNLOAD_BYTES:
                    raise FetchError(
                        f"failed to download pin {pin.id} from {pin.url}: "
                        f"response exceeds {MAX_DOWNLOAD_BYTES} bytes"
                    )
                chunks.append(chunk)
            return b"".join(chunks)
    except FetchError:
        raise
    except (OSError, URLError, HTTPError) as exc:
        raise FetchError(
            f"failed to download pin {pin.id} from {pin.url}: {exc}"
        ) from exc


def ensure_cached(pin: Pin, cache_dir: Path, *, offline: bool) -> Path:
    cache_dir.mkdir(parents=True, exist_ok=True)
    target = _cache_target(pin, cache_dir)

    if target.exists() and _sha256_file(target) == pin.sha256:
        return target

    if target.exists() and offline:
        actual = _sha256_file(target)
        raise ChecksumError(
            f"checksum mismatch for pin {pin.id} ({pin.filename}): "
            f"expected {pin.sha256}, got {actual}"
        )

    if not pin.url:
        bundled = resources.files("anki_decks.enrichment").joinpath(pin.filename)
        if not bundled.is_file():
            raise SchemaError(f"bundled pin missing: {pin.filename}")
        data = bundled.read_bytes()
        actual = _sha256_bytes(data)
        if actual != pin.sha256:
            raise ChecksumError(
                f"checksum mismatch for pin {pin.id} ({pin.filename}): "
                f"expected {pin.sha256}, got {actual}"
            )
        tmp = cache_dir / f"{target.name}.tmp"
        try:
            tmp.write_bytes(data)
            os.replace(tmp, target)
        except Exception:
            if tmp.exists():
                tmp.unlink()
            raise
        return target

    if not target.exists() and offline:
        raise MissingSourceError(
            f"missing cached source for pin {pin.id}: {target} (offline or unavailable)"
        )

    data = _download(pin)
    actual = _sha256_bytes(data)
    if actual != pin.sha256:
        raise ChecksumError(
            f"checksum mismatch for pin {pin.id} ({pin.filename}): "
            f"expected {pin.sha256}, got {actual}"
        )

    tmp = cache_dir / f"{target.name}.tmp"
    try:
        tmp.write_bytes(data)
        os.replace(tmp, target)
    except Exception:
        if tmp.exists():
            tmp.unlink()
        raise
    return target


def load_spine(path: Path) -> list[tuple[str, str, str, str]]:
    if not path.is_file():
        raise SchemaError(f"spine file not found: {path}")
    with path.open(encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        missing = [
            c for c in SPINE_REQUIRED_COLUMNS if c not in (reader.fieldnames or [])
        ]
        if missing:
            raise SchemaError(f"spine missing required column(s): {', '.join(missing)}")
        rows: list[tuple[str, str, str, str]] = []
        for row in reader:
            lemma = (row.get("lemma") or "").strip()
            pos = (row.get("pos") or "").strip()
            cefr = (row.get("cefr") or "").strip()
            provenance = (row.get("provenance") or "").strip()
            if not lemma or not pos:
                continue
            rows.append((lemma.lower(), pos, cefr, provenance))
        return rows


def load_freedict_gloss_index(
    archive_path: Path,
) -> dict[str, list[tuple[str, list[str]]]]:
    index: dict[str, list[tuple[str, list[str]]]] = {}
    entry_count = 0
    with tarfile.open(archive_path, mode="r:xz") as tar:
        tei_member = None
        for member in tar.getmembers():
            name = member.name
            if name == "eng-rus.tei" or name.endswith("/eng-rus.tei"):
                tei_member = member
                break
        if tei_member is None:
            raise SchemaError("freedict archive missing eng-rus.tei")
        member_file = tar.extractfile(tei_member)
        if member_file is None:
            raise SchemaError("freedict archive missing eng-rus.tei")
        xml_ns = "{http://www.w3.org/XML/1998/namespace}"
        tei_entry = f"{{{TEI_NS['tei']}}}entry"
        for _event, elem in ET.iterparse(member_file, events=("end",)):
            if elem.tag not in (tei_entry, "entry"):
                continue
            entry_count += 1
            if entry_count > MAX_TEI_ENTRIES:
                raise SchemaError(
                    f"freedict tei exceeds max entries: {MAX_TEI_ENTRIES}"
                )
            orth_el = elem.find("tei:form/tei:orth", TEI_NS)
            if orth_el is None:
                orth_el = elem.find("form/orth")
            orth = (orth_el.text or "").strip() if orth_el is not None else ""
            pos_el = elem.find("tei:gramGrp/tei:pos", TEI_NS)
            if pos_el is None:
                pos_el = elem.find("gramGrp/pos")
            pos = (pos_el.text or "").strip() if pos_el is not None else ""
            quotes: list[str] = []
            for cit in elem.findall(".//tei:cit", TEI_NS) + elem.findall(".//cit"):
                if cit.get("type") != "trans":
                    continue
                lang = cit.get(f"{xml_ns}lang") or cit.get("lang")
                if lang != "ru":
                    continue
                for quote in list(cit):
                    if quote.tag not in (f"{{{TEI_NS['tei']}}}quote", "quote"):
                        continue
                    text = (quote.text or "").strip()
                    if text:
                        quotes.append(text)
            if orth and quotes:
                index.setdefault(orth.lower(), []).append((pos.lower(), quotes))
            elem.clear()
    return index


def load_gloss_overrides() -> dict[tuple[str, str], str]:
    resource = resources.files("anki_decks.enrichment").joinpath("gloss_overrides.csv")
    if not resource.is_file():
        raise SchemaError("gloss overrides resource missing: gloss_overrides.csv")
    reader = csv.DictReader(io.StringIO(resource.read_text(encoding="utf-8")))
    fieldnames = reader.fieldnames or []
    required = ("lemma", "pos", "gloss_ru")
    missing = [c for c in required if c not in fieldnames]
    if missing:
        raise SchemaError(
            f"gloss overrides missing required column(s): {', '.join(missing)}"
        )
    out: dict[tuple[str, str], str] = {}
    for row in reader:
        lemma = (row.get("lemma") or "").strip()
        pos = (row.get("pos") or "").strip()
        gloss_ru = (row.get("gloss_ru") or "").strip()
        if not lemma or not pos or not gloss_ru:
            continue
        key = (lemma.lower(), pos)
        if key in out:
            continue
        out[key] = gloss_ru
    return out


def load_kaikki_gloss_index(path: Path) -> dict[tuple[str, str], str]:
    with path.open(encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        fieldnames = reader.fieldnames or []
        required = ("lemma", "pos", "gloss_ru")
        missing = [c for c in required if c not in fieldnames]
        if missing:
            raise SchemaError(
                f"kaikki gloss missing required column(s): {', '.join(missing)}"
            )
        out: dict[tuple[str, str], str] = {}
        for row in reader:
            lemma = (row.get("lemma") or "").strip()
            pos = (row.get("pos") or "").strip()
            gloss_ru = (row.get("gloss_ru") or "").strip()
            if not lemma or not pos or not gloss_ru:
                continue
            key = (lemma.lower(), pos)
            if key in out:
                continue
            out[key] = gloss_ru
        return out


def _open_tar_member_text(archive: Path, exact_member_name: str) -> io.TextIOWrapper:
    with tarfile.open(archive, mode="r:bz2") as tar:
        matches = [
            member
            for member in tar.getmembers()
            if Path(member.name).name == exact_member_name
        ]
        if len(matches) == 0:
            raise SchemaError(f"archive missing {exact_member_name}")
        if len(matches) > 1:
            raise SchemaError(f"archive has duplicate {exact_member_name}")
        member_file = tar.extractfile(matches[0])
        if member_file is None:
            raise SchemaError(f"archive missing {exact_member_name}")
        payload = member_file.read()
    return io.TextIOWrapper(
        io.BytesIO(payload), encoding="utf-8", errors="strict", newline=""
    )


def load_tatoeba_sentences(archive: Path) -> dict[str, tuple[str, str, str]]:
    index: dict[str, tuple[str, str, str]] = {}
    with _open_tar_member_text(archive, "sentences_detailed.csv") as f:
        # Tatoeba dumps are raw TSV (no CSV quoting); default quotechar would
        # corrupt sentence text that contains ASCII double quotes.
        reader = csv.reader(f, delimiter="\t", quoting=csv.QUOTE_NONE)
        for fields in reader:
            if len(fields) < 4:
                continue
            sid = fields[0].strip()
            lang = fields[1].strip()
            text = fields[2].strip()
            username = fields[3].strip()
            if not sid or lang not in {"eng", "rus"} or not text:
                continue
            index[sid] = (lang, text, username)
    return index


def load_tatoeba_links(archive: Path) -> list[tuple[str, str]]:
    links: list[tuple[str, str]] = []
    with _open_tar_member_text(archive, "links.csv") as f:
        reader = csv.reader(f, delimiter="\t", quoting=csv.QUOTE_NONE)
        for fields in reader:
            if len(fields) < 2:
                continue
            left = fields[0].strip()
            right = fields[1].strip()
            if not left or not right:
                continue
            links.append((left, right))
    return links


def derive_en_ru_pairs(
    sentences: dict[str, tuple[str, str, str]],
    links: list[tuple[str, str]],
) -> list[dict[str, str]]:
    out: list[dict[str, str]] = []
    seen: set[frozenset[str]] = set()
    for left_id, right_id in links:
        left = sentences.get(left_id)
        right = sentences.get(right_id)
        if left is None or right is None:
            continue
        left_lang, left_text, left_user = left
        right_lang, right_text, right_user = right
        if {left_lang, right_lang} != {"eng", "rus"}:
            continue
        if left_lang == "eng":
            en_id, ru_id = left_id, right_id
            en_text, ru_text = left_text, right_text
            en_user, ru_user = left_user, right_user
        else:
            en_id, ru_id = right_id, left_id
            en_text, ru_text = right_text, left_text
            en_user, ru_user = right_user, left_user
        if not en_text or not ru_text:
            continue
        if not (en_id.isdigit() and ru_id.isdigit()):
            continue
        key = frozenset({en_id, ru_id})
        if key in seen:
            continue
        seen.add(key)
        out.append(
            {
                "en_id": en_id,
                "ru_id": ru_id,
                "en_text": en_text,
                "ru_text": ru_text,
                "en_username": en_user,
                "ru_username": ru_user,
            }
        )
    out.sort(key=lambda r: (int(r["en_id"]), int(r["ru_id"])))
    return out


def map_spine_pos(pos: str) -> str | None:
    return POS_ALIASES.get(pos.lower())


def _select_indexed(
    entries: list[tuple[str, list[str]]], spine_pos: str
) -> tuple[str, str]:
    aliased = map_spine_pos(spine_pos)
    if aliased is not None:
        for fd_pos, quotes in entries:
            if fd_pos == aliased:
                return rank_quotes(quotes), "pos"
    return rank_quotes(entries[0][1]), "lemma_fallback"


def select_gloss(
    index: dict[str, list[tuple[str, list[str]]]],
    lemma: str,
    spine_pos: str,
    overrides: dict[tuple[str, str], str],
    kaikki_index: dict[tuple[str, str], str],
) -> tuple[str, str] | None:
    key = (lemma.strip().lower(), spine_pos.strip())
    if key in overrides:
        gloss = overrides[key].strip()
        if gloss:
            return gloss, "override"
    if key in kaikki_index:
        gloss = kaikki_index[key].strip()
        if gloss:
            return gloss, "kaikki"
    entries = index.get(lemma, [])
    if entries:
        return _select_indexed(entries, spine_pos)
    if "/" not in lemma:
        return None
    for raw in lemma.split("/"):
        part = raw.strip().lower()
        if not part or part not in index:
            continue
        gloss, _kind = _select_indexed(index[part], spine_pos)
        return gloss, "slash_variant"
    return None


def _lemma_token_in_en(lemma: str, en_text: str) -> bool:
    return (
        re.search(
            rf"(?<!\w){re.escape(lemma.lower())}(?!\w)",
            en_text.lower(),
            flags=re.UNICODE,
        )
        is not None
    )


def select_example(
    pairs: Sequence[dict[str, str]], lemma: str
) -> dict[str, str] | None:
    for row in pairs:
        en = row["en_text"]
        ru = row["ru_text"]
        if not en or not ru:
            continue
        if not (EXAMPLE_EN_MIN_LEN <= len(en) <= EXAMPLE_EN_MAX_LEN):
            continue
        if not _lemma_token_in_en(lemma, en):
            continue
        return row
    return None


def join_enrichment(
    spine_rows: Sequence[tuple[str, str, str, str]],
    gloss_index: dict[str, list[tuple[str, list[str]]]],
    pairs: Sequence[dict[str, str]],
    overrides: dict[tuple[str, str], str],
    kaikki_index: dict[tuple[str, str], str],
) -> tuple[list[GlossRow], list[ExampleRow], int, int, int, int, int]:
    gloss_rows: list[GlossRow] = []
    example_rows: list[ExampleRow] = []
    gloss_match_pos = 0
    gloss_match_lemma_fallback = 0
    gloss_match_slash_variant = 0
    gloss_match_override = 0
    gloss_match_kaikki = 0
    for lemma, pos, _, _ in spine_rows:
        hit = select_gloss(gloss_index, lemma, pos, overrides, kaikki_index)
        if hit is None:
            continue
        gloss, kind = hit
        gloss_rows.append(
            GlossRow(lemma=lemma, pos=pos, gloss_ru=gloss, match_kind=kind)
        )
        if kind == "pos":
            gloss_match_pos += 1
        elif kind == "lemma_fallback":
            gloss_match_lemma_fallback += 1
        elif kind == "slash_variant":
            gloss_match_slash_variant += 1
        elif kind == "override":
            gloss_match_override += 1
        elif kind == "kaikki":
            gloss_match_kaikki += 1
        else:
            raise SchemaError(f"invalid gloss match kind: {kind}")
        ex = select_example(pairs, lemma)
        if ex:
            example_rows.append(
                ExampleRow(
                    lemma=lemma,
                    pos=pos,
                    en_text=ex["en_text"],
                    ru_text=ex["ru_text"],
                    en_id=ex["en_id"],
                    ru_id=ex["ru_id"],
                    en_username=ex["en_username"],
                    ru_username=ex["ru_username"],
                )
            )
    return (
        gloss_rows,
        example_rows,
        gloss_match_pos,
        gloss_match_lemma_fallback,
        gloss_match_slash_variant,
        gloss_match_override,
        gloss_match_kaikki,
    )


def load_morph_index(
    path: Path,
) -> tuple[dict[tuple[str, str], str], dict[str, list[tuple[str, str]]]]:
    with path.open(encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        missing = [
            c for c in FORMS_REQUIRED_COLUMNS if c not in (reader.fieldnames or [])
        ]
        if missing:
            raise SchemaError(f"morph missing required column(s): {', '.join(missing)}")
        by_pos: dict[tuple[str, str], str] = {}
        by_lemma_rows: dict[str, list[tuple[str, str]]] = {}
        seen_pos_for_lemma: dict[str, set[str]] = {}
        for row in reader:
            lemma = (row.get("lemma") or "").strip().lower()
            pos = (row.get("pos") or "").strip()
            forms = (row.get("forms") or "").strip()
            if not lemma or not pos or not forms:
                continue
            by_pos.setdefault((lemma, pos), forms)
            seen = seen_pos_for_lemma.setdefault(lemma, set())
            if pos not in seen:
                seen.add(pos)
                by_lemma_rows.setdefault(lemma, []).append((pos, forms))
        return by_pos, by_lemma_rows


def attach_forms(
    gloss_rows: list[GlossRow],
    by_pos: dict[tuple[str, str], str],
    by_lemma_rows: dict[str, list[tuple[str, str]]],
) -> tuple[list[FormRow], int, int]:
    form_rows: list[FormRow] = []
    match_pos = match_fb = 0
    for g in gloss_rows:
        key = (g.lemma, g.pos)
        if key in by_pos:
            form_rows.append(FormRow(g.lemma, g.pos, by_pos[key], "pos"))
            match_pos += 1
        else:
            rows = by_lemma_rows.get(g.lemma, [])
            if len(rows) == 1:
                form_rows.append(FormRow(g.lemma, g.pos, rows[0][1], "lemma_fallback"))
                match_fb += 1
    return form_rows, match_pos, match_fb


def write_artifacts(
    *,
    gloss_rows: list[GlossRow],
    example_rows: list[ExampleRow],
    form_rows: list[FormRow],
    forms_match_pos: int,
    forms_match_lemma_fallback: int,
    pins: Sequence[Pin],
    output_dir: Path,
    spine_path: Path,
    spine_row_count: int,
    gloss_match_pos: int,
    gloss_match_lemma_fallback: int,
    gloss_match_slash_variant: int,
    gloss_match_override: int,
    gloss_match_kaikki: int,
) -> None:
    gloss_tmp = output_dir / "gloss.csv.tmp"
    examples_tmp = output_dir / "examples.csv.tmp"
    forms_tmp = output_dir / "forms.csv.tmp"
    manifest_tmp = output_dir / "manifest.json.tmp"
    notice_tmp = output_dir / "NOTICE.tmp"

    with gloss_tmp.open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["lemma", "pos", "gloss_ru", "match_kind"])
        for row in gloss_rows:
            writer.writerow([row.lemma, row.pos, row.gloss_ru, row.match_kind])

    with examples_tmp.open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(
            [
                "lemma",
                "pos",
                "en_text",
                "ru_text",
                "en_id",
                "ru_id",
                "en_username",
                "ru_username",
            ]
        )
        for row in example_rows:
            writer.writerow(
                [
                    row.lemma,
                    row.pos,
                    row.en_text,
                    row.ru_text,
                    row.en_id,
                    row.ru_id,
                    row.en_username,
                    row.ru_username,
                ]
            )

    with forms_tmp.open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["lemma", "pos", "forms"])
        for row in form_rows:
            writer.writerow([row.lemma, row.pos, row.forms])

    manifest = {
        "columns_examples": [
            "lemma",
            "pos",
            "en_text",
            "ru_text",
            "en_id",
            "ru_id",
            "en_username",
            "ru_username",
        ],
        "columns_forms": ["lemma", "pos", "forms"],
        "columns_gloss": ["lemma", "pos", "gloss_ru", "match_kind"],
        "example_row_count": len(example_rows),
        "forms_match_lemma_fallback": forms_match_lemma_fallback,
        "forms_match_pos": forms_match_pos,
        "forms_row_count": len(form_rows),
        "gloss_match_kaikki": gloss_match_kaikki,
        "gloss_match_lemma_fallback": gloss_match_lemma_fallback,
        "gloss_match_override": gloss_match_override,
        "gloss_match_pos": gloss_match_pos,
        "gloss_match_slash_variant": gloss_match_slash_variant,
        "gloss_row_count": len(gloss_rows),
        "pairs_source": PAIRS_SOURCE,
        "pins": [
            {
                "attribution": pin.attribution,
                "filename": pin.filename,
                "id": pin.id,
                "license": pin.license,
                "sha256": pin.sha256,
                "url": pin.url,
            }
            for pin in pins
        ],
        "schema_version": SCHEMA_VERSION,
        "spine_basename": Path(spine_path).name,
        "spine_row_count": spine_row_count,
    }
    with manifest_tmp.open("w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2, sort_keys=True)
        f.write("\n")

    notice_tmp.write_text(NOTICE_TEXT, encoding="utf-8")

    os.replace(gloss_tmp, output_dir / "gloss.csv")
    os.replace(examples_tmp, output_dir / "examples.csv")
    os.replace(forms_tmp, output_dir / "forms.csv")
    os.replace(manifest_tmp, output_dir / "manifest.json")
    os.replace(notice_tmp, output_dir / "NOTICE")


def build_enrichment(
    *,
    spine_path: Path,
    cache_dir: Path,
    output_dir: Path,
    offline: bool,
    pins: Sequence[Pin] | None = None,
) -> EnrichBuildResult:
    pin_list = list(pins) if pins is not None else load_pins()
    required = {
        "freedict",
        "tatoeba_sentences_detailed",
        "tatoeba_links",
        "morph_forms",
        "kaikki_gloss",
    }
    if len(pin_list) != 5 or {p.id for p in pin_list} != required:
        raise SchemaError(
            "pins must include freedict, tatoeba_sentences_detailed, "
            "tatoeba_links, morph_forms, and kaikki_gloss"
        )

    by_id = {p.id: p for p in pin_list}
    freedict_path = ensure_cached(by_id["freedict"], cache_dir, offline=offline)
    sentences_path = ensure_cached(
        by_id["tatoeba_sentences_detailed"], cache_dir, offline=offline
    )
    links_path = ensure_cached(by_id["tatoeba_links"], cache_dir, offline=offline)
    morph_path = ensure_cached(by_id["morph_forms"], cache_dir, offline=offline)
    kaikki_path = ensure_cached(by_id["kaikki_gloss"], cache_dir, offline=offline)
    spine_rows = load_spine(spine_path)
    gloss_index = load_freedict_gloss_index(freedict_path)
    pairs = derive_en_ru_pairs(
        load_tatoeba_sentences(sentences_path),
        load_tatoeba_links(links_path),
    )
    overrides = load_gloss_overrides()
    kaikki_index = load_kaikki_gloss_index(kaikki_path)
    gloss_rows, example_rows, g_pos, g_fb, g_slash, g_override, g_kaikki = (
        join_enrichment(spine_rows, gloss_index, pairs, overrides, kaikki_index)
    )
    by_pos, by_lemma_rows = load_morph_index(morph_path)
    form_rows, f_pos, f_fb = attach_forms(gloss_rows, by_pos, by_lemma_rows)
    output_dir.mkdir(parents=True, exist_ok=True)
    write_artifacts(
        gloss_rows=gloss_rows,
        example_rows=example_rows,
        form_rows=form_rows,
        forms_match_pos=f_pos,
        forms_match_lemma_fallback=f_fb,
        pins=pin_list,
        output_dir=output_dir,
        spine_path=spine_path,
        spine_row_count=len(spine_rows),
        gloss_match_pos=g_pos,
        gloss_match_lemma_fallback=g_fb,
        gloss_match_slash_variant=g_slash,
        gloss_match_override=g_override,
        gloss_match_kaikki=g_kaikki,
    )
    return EnrichBuildResult(
        spine_row_count=len(spine_rows),
        gloss_row_count=len(gloss_rows),
        gloss_match_pos=g_pos,
        gloss_match_lemma_fallback=g_fb,
        gloss_match_slash_variant=g_slash,
        gloss_match_override=g_override,
        gloss_match_kaikki=g_kaikki,
        example_row_count=len(example_rows),
        forms_row_count=len(form_rows),
        forms_match_pos=f_pos,
        forms_match_lemma_fallback=f_fb,
        output_dir=output_dir,
    )
