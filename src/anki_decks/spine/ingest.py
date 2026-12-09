"""CEFR spine ingest: cache, normalize, merge, and write artifacts."""

from __future__ import annotations

import csv
import hashlib
import json
import os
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

from anki_decks.spine.model import (
    ALLOWED_HOSTS,
    CEFRJ_BANDS,
    MAX_DOWNLOAD_BYTES,
    OCTANOVE_BANDS,
    REQUIRED_COLUMNS,
    SCHEMA_VERSION,
    BuildResult,
    ChecksumError,
    FetchError,
    MissingSourceError,
    Pin,
    SchemaError,
    SpineRow,
)


def load_pins() -> list[Pin]:
    pins_resource = resources.files("anki_decks.spine").joinpath("pins.json")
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
        with opener.open(request, timeout=60) as response:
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

    if target.exists():
        actual = _sha256_file(target)
        if actual == pin.sha256:
            return target
        if offline:
            raise ChecksumError(
                f"checksum mismatch for pin {pin.id} ({pin.filename}): "
                f"expected {pin.sha256}, got {actual}"
            )
    elif offline:
        raise MissingSourceError(
            f"missing cached source for pin {pin.id}: {target} (offline or unavailable)"
        )

    data = _download(pin)
    actual = hashlib.sha256(data).hexdigest()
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


def load_profile(
    path: Path,
    *,
    provenance: str,
    source_filename: str,
) -> list[SpineRow]:
    allowed = CEFRJ_BANDS if provenance == "cefrj" else OCTANOVE_BANDS
    with path.open(encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        missing = [c for c in REQUIRED_COLUMNS if c not in (reader.fieldnames or [])]
        if missing:
            cols = ", ".join(missing)
            raise SchemaError(
                f"source {source_filename} missing required column(s): {cols}"
            )
        rows: list[SpineRow] = []
        for row in reader:
            headword = (row.get("headword") or "").strip()
            pos = (row.get("pos") or "").strip()
            cefr = (row.get("CEFR") or "").strip()
            if not headword or not pos or not cefr:
                continue
            if cefr not in allowed:
                raise SchemaError(
                    f"source {source_filename} has disallowed CEFR {cefr} "
                    f"for provenance {provenance}"
                )
            rows.append(
                SpineRow(
                    lemma=headword.lower(),
                    pos=pos,
                    cefr=cefr,
                    provenance=provenance,
                )
            )
        return rows


def merge_rows(
    cefrj_rows: list[SpineRow],
    octanove_rows: list[SpineRow],
) -> tuple[list[SpineRow], int, int]:
    merged: dict[tuple[str, str], SpineRow] = {}
    collisions_in_file = 0
    collisions_cross_source = 0

    for row in cefrj_rows:
        key = (row.lemma, row.pos)
        if key in merged:
            collisions_in_file += 1
            continue
        merged[key] = row

    for row in octanove_rows:
        key = (row.lemma, row.pos)
        if key in merged:
            if merged[key].provenance == "cefrj":
                collisions_cross_source += 1
            else:
                collisions_in_file += 1
            continue
        merged[key] = row

    return list(merged.values()), collisions_in_file, collisions_cross_source


def write_artifacts(
    rows: list[SpineRow],
    pins: Sequence[Pin],
    output_dir: Path,
    *,
    collisions_in_file: int,
    collisions_cross_source: int,
) -> None:
    csv_tmp = output_dir / "spine.csv.tmp"
    manifest_tmp = output_dir / "manifest.json.tmp"
    csv_final = output_dir / "spine.csv"
    manifest_final = output_dir / "manifest.json"

    with csv_tmp.open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["lemma", "pos", "cefr", "provenance"])
        for row in rows:
            writer.writerow([row.lemma, row.pos, row.cefr, row.provenance])

    manifest = {
        "collisions_cross_source": collisions_cross_source,
        "collisions_in_file": collisions_in_file,
        "columns": ["lemma", "pos", "cefr", "provenance"],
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
        "row_count": len(rows),
        "schema_version": SCHEMA_VERSION,
    }
    with manifest_tmp.open("w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2, sort_keys=True)
        f.write("\n")

    os.replace(csv_tmp, csv_final)
    os.replace(manifest_tmp, manifest_final)


def build_spine(
    *,
    cache_dir: Path,
    output_dir: Path,
    offline: bool,
    pins: Sequence[Pin] | None = None,
) -> BuildResult:
    pin_list = list(pins) if pins is not None else load_pins()
    if len(pin_list) != 2 or {p.id for p in pin_list} != {"cefrj", "octanove"}:
        raise SchemaError("pins must include cefrj and octanove")

    by_id = {p.id: p for p in pin_list}
    path_cefrj = ensure_cached(by_id["cefrj"], cache_dir, offline=offline)
    path_octanove = ensure_cached(by_id["octanove"], cache_dir, offline=offline)

    cefrj_rows = load_profile(
        path_cefrj,
        provenance="cefrj",
        source_filename=by_id["cefrj"].filename,
    )
    octanove_rows = load_profile(
        path_octanove,
        provenance="octanove",
        source_filename=by_id["octanove"].filename,
    )
    rows, c_in, c_cross = merge_rows(cefrj_rows, octanove_rows)
    if not any(r.cefr == "C2" and r.provenance == "octanove" for r in rows):
        raise SchemaError("spine requires at least one C2 row from octanove")

    output_dir.mkdir(parents=True, exist_ok=True)
    write_artifacts(
        rows,
        pin_list,
        output_dir,
        collisions_in_file=c_in,
        collisions_cross_source=c_cross,
    )
    return BuildResult(
        row_count=len(rows),
        collisions_in_file=c_in,
        collisions_cross_source=c_cross,
        output_dir=output_dir,
    )
