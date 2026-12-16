"""Unit tests for enrichment gloss/example join logic."""

from __future__ import annotations

import csv
import io
import sys
import tarfile
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
from anki_decks.enrichment.ingest import (
    _open_tar_member_text,
    attach_forms,
    derive_en_ru_pairs,
    join_enrichment,
    load_freedict_gloss_index,
    load_morph_index,
    load_spine,
    load_tatoeba_links,
    load_tatoeba_sentences,
    rank_quotes,
    select_example,
    select_gloss,
)
from anki_decks.enrichment.model import GlossRow, SchemaError
from enrichment_tatoeba_fixtures import make_tatoeba_archives  # noqa: E402

FIXTURES = Path(__file__).parent / "fixtures" / "enrichment"
MORPH_FIXTURE = FIXTURES / "morph" / "morph-en-forms.csv"


def _make_freedict_archive(tei_bytes: bytes, dest: Path) -> Path:
    with tarfile.open(dest, mode="w:xz") as tar:
        info = tarfile.TarInfo(name="eng-rus/eng-rus.tei")
        info.size = len(tei_bytes)
        tar.addfile(info, io.BytesIO(tei_bytes))
    return dest


@pytest.fixture
def freedict_archive(tmp_path: Path) -> Path:
    tei = (FIXTURES / "freedict_sample.tei").read_bytes()
    return _make_freedict_archive(tei, tmp_path / "freedict-sample.src.tar.xz")


@pytest.fixture
def derived_pairs(tmp_path: Path) -> list[dict[str, str]]:
    s_path, l_path = make_tatoeba_archives(tmp_path)
    return derive_en_ru_pairs(
        load_tatoeba_sentences(s_path), load_tatoeba_links(l_path)
    )


def test_golden_join(
    freedict_archive: Path, derived_pairs: list[dict[str, str]]
) -> None:
    spine_rows = load_spine(FIXTURES / "spine_sample.csv")
    gloss_index = load_freedict_gloss_index(freedict_archive)
    gloss_rows, example_rows, g_pos, g_fb, g_slash, g_override, g_kaikki = (
        join_enrichment(spine_rows, gloss_index, derived_pairs, {}, {})
    )

    assert g_pos == 3
    assert g_fb == 1
    assert g_slash == 0
    assert g_override == 0
    assert g_kaikki == 0
    assert len(example_rows) == 4
    assert "zeitgeist" not in {r.lemma for r in gloss_rows}

    gloss_buf = io.StringIO()
    writer = csv.writer(gloss_buf, lineterminator="\n")
    writer.writerow(["lemma", "pos", "gloss_ru", "match_kind"])
    for row in gloss_rows:
        writer.writerow([row.lemma, row.pos, row.gloss_ru, row.match_kind])
    assert gloss_buf.getvalue() == (FIXTURES / "expected_gloss.csv").read_text(
        encoding="utf-8"
    )

    examples_buf = io.StringIO()
    writer = csv.writer(examples_buf, lineterminator="\n")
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
    assert examples_buf.getvalue() == (FIXTURES / "expected_examples.csv").read_text(
        encoding="utf-8"
    )


def test_rank_quotes_prefers_nravitsya_over_like_slang() -> None:
    assert rank_quotes(["лайкать", "нравиться"]) == "нравиться"


def test_rank_quotes_demotes_vezde() -> None:
    assert rank_quotes(["везде", "за границей"]) == "за границей"


def test_rank_quotes_demotes_stressed_like_slang() -> None:
    assert rank_quotes(["ла́йкать", "нра́виться"]) == "нра́виться"


def test_slash_variant_first_part() -> None:
    result = select_gloss(
        {"airplane": [("n", ["самолёт"])]},
        "airplane/aeroplane",
        "noun",
        {},
        {},
    )
    assert result == ("самолёт", "slash_variant")


def test_slash_left_to_right() -> None:
    result = select_gloss(
        {
            "center": [("n", ["центр"])],
            "centre": [("n", ["Центр"])],
        },
        "center/centre",
        "noun",
        {},
        {},
    )
    assert result == ("центр", "slash_variant")


def test_exact_lemma_precedes_slash() -> None:
    result = select_gloss(
        {
            "a/b": [("n", ["exact"])],
            "a": [("n", ["part"])],
        },
        "a/b",
        "noun",
        {},
        {},
    )
    assert result == ("exact", "pos")


def test_slash_miss_returns_none() -> None:
    result = select_gloss(
        {"airplane": [("n", ["самолёт"])]},
        "nope/nada",
        "noun",
        {},
        {},
    )
    assert result is None


def test_slash_skips_empty_and_earlier_misses() -> None:
    index = {
        "airplane": [("n", ["самолёт"])],
        "check-in": [("n", ["регистрация"])],
    }
    assert select_gloss(index, "airplane/", "noun", {}, {}) == (
        "самолёт",
        "slash_variant",
    )
    assert select_gloss(index, "check-in counter/check-in", "noun", {}, {}) == (
        "регистрация",
        "slash_variant",
    )


def test_join_counts_slash_not_as_fallback() -> None:
    gloss_rows, example_rows, g_pos, g_fb, g_slash, g_override, g_kaikki = (
        join_enrichment(
            [
                ("airplane/aeroplane", "noun", "A2", "cefrj"),
                ("center/centre", "noun", "B1", "cefrj"),
                ("nope/nada", "noun", "A1", "cefrj"),
            ],
            {
                "airplane": [("n", ["самолёт"])],
                "center": [("n", ["центр"])],
                "centre": [("n", ["Центр"])],
            },
            [],
            {},
            {},
        )
    )
    assert (g_pos, g_fb, g_slash, g_override, g_kaikki) == (0, 0, 2, 0, 0)
    assert g_pos + g_fb + g_slash + g_override + g_kaikki == len(gloss_rows)
    assert [row.lemma for row in gloss_rows] == [
        "airplane/aeroplane",
        "center/centre",
    ]
    assert all(row.match_kind == "slash_variant" for row in gloss_rows)
    assert example_rows == []


def test_modal_auxiliary_aliases_to_verb() -> None:
    result = select_gloss(
        {"can": [("n", ["бидон"]), ("v", ["мочь", "уметь"])]},
        "can",
        "modal auxiliary",
        {},
        {},
    )
    assert result == ("мочь", "pos")


def test_override_precedes_freedict() -> None:
    result = select_gloss(
        {"will": [("v", ["хотеть", "желать"])]},
        "will",
        "modal auxiliary",
        {("will", "modal auxiliary"): "будет"},
        {},
    )
    assert result == ("будет", "override")


def test_override_without_freedict() -> None:
    result = select_gloss(
        {},
        "will",
        "modal auxiliary",
        {("will", "modal auxiliary"): "будет"},
        {},
    )
    assert result == ("будет", "override")


def test_join_counts_override() -> None:
    gloss_rows, example_rows, g_pos, g_fb, g_slash, g_override, g_kaikki = (
        join_enrichment(
            [("will", "modal auxiliary", "A1", "cefrj")],
            {},
            [],
            {("will", "modal auxiliary"): "будет"},
            {},
        )
    )
    assert (g_pos, g_fb, g_slash, g_override, g_kaikki) == (0, 0, 0, 1, 0)
    assert g_pos + g_fb + g_slash + g_override + g_kaikki == len(gloss_rows)
    assert gloss_rows[0].gloss_ru == "будет"
    assert gloss_rows[0].match_kind == "override"
    assert example_rows == []


def test_kaikki_primary_precedes_freedict() -> None:
    result = select_gloss(
        {"house": [("n", ["здание"])]},
        "house",
        "noun",
        {},
        {("house", "noun"): "дом"},
    )
    assert result == ("дом", "kaikki")


def test_override_precedes_kaikki() -> None:
    result = select_gloss(
        {"act": [("n", ["акт"])]},
        "act",
        "noun",
        {("act", "noun"): "действие"},
        {("act", "noun"): "акт"},
    )
    assert result == ("действие", "override")


def test_kaikki_miss_falls_back_to_freedict() -> None:
    result = select_gloss(
        {"abandon": [("v", ["покидать"])]},
        "abandon",
        "verb",
        {},
        {},
    )
    assert result == ("покидать", "pos")


def test_kaikki_does_not_slash_resolve() -> None:
    result = select_gloss(
        {"airplane": [("n", ["самолёт"])]},
        "airplane/aeroplane",
        "noun",
        {},
        {("airplane", "noun"): "аэроплан"},
    )
    assert result == ("самолёт", "slash_variant")


def test_kaikki_does_not_lemma_fallback_across_pos() -> None:
    result = select_gloss(
        {"cast": [("v", ["бросать"])]},
        "cast",
        "verb",
        {},
        {("cast", "noun"): "слепок"},
    )
    assert result == ("бросать", "pos")


def test_join_counts_kaikki() -> None:
    gloss_rows, example_rows, g_pos, g_fb, g_slash, g_override, g_kaikki = (
        join_enrichment(
            [("house", "noun", "A1", "cefrj")],
            {"house": [("n", ["здание"])]},
            [],
            {},
            {("house", "noun"): "дом"},
        )
    )
    assert (g_pos, g_fb, g_slash, g_override, g_kaikki) == (0, 0, 0, 0, 1)
    assert g_pos + g_fb + g_slash + g_override + g_kaikki == len(gloss_rows)
    assert gloss_rows[0].match_kind == "kaikki"
    assert gloss_rows[0].gloss_ru == "дом"
    assert example_rows == []


def test_unknown_pos_lemma_fallback(freedict_archive: Path) -> None:
    gloss_index = load_freedict_gloss_index(freedict_archive)
    result = select_gloss(gloss_index, "abandon", "foobar", {}, {})
    assert result == ("бесшабашность", "lemma_fallback")


def test_example_optional_and_length_reject(
    derived_pairs: list[dict[str, str]],
) -> None:
    assert select_example(derived_pairs, "zeitgeist") is None
    hello = select_example(derived_pairs, "hello")
    assert hello is not None
    assert hello["en_id"] == "1"
    assert len(hello["en_text"]) <= 120


def test_spine_missing_file(tmp_path: Path) -> None:
    with pytest.raises(SchemaError, match="spine file not found"):
        load_spine(tmp_path / "missing.csv")


def test_spine_missing_column(tmp_path: Path) -> None:
    path = tmp_path / "bad.csv"
    path.write_text("lemma,pos,cefr\nx,noun,A1\n", encoding="utf-8")
    with pytest.raises(SchemaError, match="spine missing required column"):
        load_spine(path)


def test_tatoeba_sentences_preserve_ascii_quotes(tmp_path: Path) -> None:
    archive = tmp_path / "sentences_detailed.tar.bz2"
    payload = (
        '13\teng\tHe said "hello".\talice\t2020-01-01 00:00:00\t2020-01-01 00:00:00\n'
        '14\trus\tОн сказал "привет".\tbob\t2020-01-01 00:00:00\t2020-01-01 00:00:00\n'
    ).encode()
    with tarfile.open(archive, mode="w:bz2") as tar:
        info = tarfile.TarInfo(name="sentences_detailed.csv")
        info.size = len(payload)
        tar.addfile(info, io.BytesIO(payload))
    sentences = load_tatoeba_sentences(archive)
    assert sentences["13"] == ("eng", 'He said "hello".', "alice")
    assert sentences["14"][1] == 'Он сказал "привет".'


def test_tatoeba_archive_missing_member(tmp_path: Path) -> None:
    archive = tmp_path / "empty.tar.bz2"
    with tarfile.open(archive, mode="w:bz2") as tar:
        payload = b"x\n"
        info = tarfile.TarInfo(name="other.csv")
        info.size = len(payload)
        tar.addfile(info, io.BytesIO(payload))
    with pytest.raises(SchemaError, match="archive missing sentences_detailed.csv"):
        _open_tar_member_text(archive, "sentences_detailed.csv")


def test_tatoeba_archive_duplicate_member(tmp_path: Path) -> None:
    archive = tmp_path / "dup.tar.bz2"
    payload = b"1\teng\tHi\talice\n"
    with tarfile.open(archive, mode="w:bz2") as tar:
        for name in ("a/sentences_detailed.csv", "b/sentences_detailed.csv"):
            info = tarfile.TarInfo(name=name)
            info.size = len(payload)
            tar.addfile(info, io.BytesIO(payload))
    with pytest.raises(
        SchemaError, match="archive has duplicate sentences_detailed.csv"
    ):
        _open_tar_member_text(archive, "sentences_detailed.csv")


def test_attach_forms_pos_hit_fallback_and_multi_skip() -> None:
    by_pos, by_lemma_rows = load_morph_index(MORPH_FIXTURE)
    gloss_rows = [
        GlossRow("go", "verb", "идти", "pos"),
        GlossRow("sheep", "verb", "овца", "lemma_fallback"),
        GlossRow("access", "verb", "доступ", "pos"),
        GlossRow("missing", "noun", "нет", "pos"),
    ]
    form_rows, match_pos, match_fb = attach_forms(gloss_rows, by_pos, by_lemma_rows)
    assert match_pos == 1
    assert match_fb == 1
    by_identity = {(r.lemma, r.pos): r for r in form_rows}
    assert by_identity[("go", "verb")].forms == "goes, went, gone"
    assert by_identity[("go", "verb")].match_kind == "pos"
    assert by_identity[("sheep", "verb")].forms == "sheep"
    assert by_identity[("sheep", "verb")].match_kind == "lemma_fallback"
    assert ("access", "verb") not in by_identity
    assert ("missing", "noun") not in by_identity
