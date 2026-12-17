import re

import pytest

from back.saju.calculator import SajuResult
from back.saju.interpreter import TEXTS, interpret

STEMS = "甲乙丙丁戊己庚辛壬癸"
TOPICS = ["성격", "재물", "직업", "애정"]
ELEMENTS = ["목", "화", "토", "금", "수"]
# 불안을 주는 단정에 쓰이는 말 (PRD 6장 F5)
FORBIDDEN = [
    "질병", "질환", "병에", "병이", "암에", "수술", "사고", "사망", "죽", "단명", "수명",
    "이혼", "이별", "사별", "파산", "파탄", "빚", "망하", "망할", "실패", "불행", "불운",
    "재앙", "액운", "흉", "반드시", "틀림없이", "절대",
]


def make_result(
    counts: tuple[int, int, int, int, int], day: str = "甲子", hour: str | None = "甲子"
) -> SajuResult:
    """목업 사주. counts는 목, 화, 토, 금, 수의 개수다. 기둥의 글자와는 맞추지 않는다."""
    return SajuResult(
        year="甲子",
        month="甲子",
        day=day,
        hour=hour,
        elements=dict(zip(ELEMENTS, counts, strict=True)),
        warnings=[],
    )


def all_texts() -> list[str]:
    return [
        *(text for topics in TEXTS["day_master"].values() for text in topics.values()),
        *(text for levels in TEXTS["elements"].values() for text in levels.values()),
        TEXTS["balance"],
    ]


def many(name: str) -> str:
    return TEXTS["elements"][name]["많음"]


def lacking(name: str) -> str:
    return TEXTS["elements"][name]["부족"]


def test_there_are_51_different_texts():
    assert len(all_texts()) == 51
    assert len(set(all_texts())) == 51


@pytest.mark.parametrize("stem", STEMS)
def test_every_day_master_has_four_topics(stem):
    day_master = interpret(make_result((2, 2, 2, 1, 1), day=stem + "子")).day_master
    assert list(day_master) == TOPICS
    assert day_master == TEXTS["day_master"][stem]
    assert all(text.strip() for text in day_master.values())


@pytest.mark.parametrize("index", range(5))
@pytest.mark.parametrize("count", range(9))
def test_element_text_follows_count(index, count):
    """한 오행만 개수를 바꾼다. 나머지는 1개라 문구가 없다."""
    counts = [1] * 5
    counts[index] = count
    name = ELEMENTS[index]
    if count == 0:
        expected = [lacking(name)]
    elif count <= 2:
        expected = [TEXTS["balance"]]
    else:
        expected = [many(name)]
    assert interpret(make_result(tuple(counts))).elements == expected


def test_all_matching_elements_are_shown():
    elements = interpret(make_result((0, 3, 4, 1, 0))).elements
    assert elements == [lacking("목"), many("화"), many("토"), lacking("수")]


def test_single_element_chart_shows_all_five():
    elements = interpret(make_result((0, 0, 8, 0, 0))).elements
    assert elements == [
        lacking("목"), lacking("화"), many("토"), lacking("금"), lacking("수"),
    ]


def test_six_characters_without_time():
    result = interpret(make_result((2, 0, 3, 0, 1), day="戊戌", hour=None))
    assert result.day_master == TEXTS["day_master"]["戊"]
    assert result.elements == [lacking("화"), many("토"), lacking("금")]


def test_six_characters_can_be_balanced():
    result = interpret(make_result((2, 1, 1, 1, 1), hour=None))
    assert result.elements == [TEXTS["balance"]]


def test_same_input_gives_same_result():
    counts = (0, 3, 3, 1, 1)
    assert interpret(make_result(counts)) == interpret(make_result(counts))


@pytest.mark.parametrize("text", all_texts())
def test_text_is_one_or_two_sentences_without_alarming_words(text):
    assert 1 <= len(re.findall(r"[.!?](?:\s|$)", text)) <= 2
    assert text.endswith(".")
    assert [word for word in FORBIDDEN if word in text] == []
