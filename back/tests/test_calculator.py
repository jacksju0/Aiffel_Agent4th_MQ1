from datetime import date, time, timedelta

import pytest

from back.saju.calculator import calculate

STEMS = "甲乙丙丁戊己庚辛壬癸"
BRANCHES = "子丑寅卯辰巳午未申酉戌亥"


# 기술명세서 4.4의 검증 사례. 기대값을 바꾸지 않는다.
@pytest.mark.parametrize(
    ("birth_date", "birth_time", "expected"),
    [
        (date(1949, 10, 1), time(12, 0), ("己丑", "癸酉", "甲子", "庚午")),
        (date(1990, 10, 10), time(14, 30), ("庚午", "丙戌", "戊申", "己未")),
        (date(2000, 1, 1), time(0, 30), ("己卯", "丙子", "戊午", "壬子")),
        (date(2000, 1, 1), time(23, 30), ("己卯", "丙子", "戊午", "甲子")),
        (date(2024, 2, 4), time(17, 0), ("癸卯", "乙丑", "戊戌", "辛酉")),
        (date(2024, 2, 4), time(17, 40), ("甲辰", "丙寅", "戊戌", "辛酉")),
        (date(2024, 2, 4), None, ("癸卯", "乙丑", "戊戌", None)),
    ],
)
def test_reference_cases(birth_date, birth_time, expected):
    result = calculate(birth_date, birth_time)
    assert (result.year, result.month, result.day, result.hour) == expected


def test_elements_count_eight_characters():
    # 庚午 丙戌 戊申 己未
    result = calculate(date(1990, 10, 10), time(14, 30))
    assert result.elements == {"목": 0, "화": 2, "토": 4, "금": 2, "수": 0}


def test_elements_count_six_characters_without_time():
    # 癸卯 乙丑 戊戌
    result = calculate(date(2024, 2, 4), None)
    assert result.elements == {"목": 2, "화": 0, "토": 3, "금": 0, "수": 1}


def test_no_warning_when_time_is_known():
    assert calculate(date(2024, 2, 4), time(17, 0)).warnings == []


def test_no_warning_on_ordinary_day_without_time():
    assert calculate(date(1990, 10, 10), None).warnings == []


def test_ipchun_day_without_time_warns_year_and_month():
    warnings = calculate(date(2024, 2, 4), None).warnings
    assert len(warnings) == 1
    assert "연주" in warnings[0] and "월주" in warnings[0]


@pytest.mark.parametrize(
    ("birth_date", "warned"),
    [
        (date(2024, 3, 5), True),  # 경칩 11:22
        (date(2024, 12, 6), False),
        (date(2024, 12, 7), True),  # 대설 00:17. 중국 시각으로는 12월 6일이다
        (date(2024, 3, 20), False),  # 춘분은 월주를 바꾸지 않는다
    ],
)
def test_term_day_without_time_warns_month_only(birth_date, warned):
    warnings = calculate(birth_date, None).warnings
    assert len(warnings) == (1 if warned else 0)
    if warned:
        assert "월주" in warnings[0] and "연주" not in warnings[0]


def test_day_and_hour_pillars_match_sexagenary_formula():
    """1900~2100년의 일주와 시주를 라이브러리 없이 구한 값과 비교한다."""
    base = date(1949, 10, 1)  # 甲子일
    current = date(1900, 1, 1)
    checked = 0
    while current <= date(2100, 12, 31):
        days = (current - base).days
        hour = checked % 24
        # 23시대는 일주를 그대로 두고 시주만 다음 날의 첫 시로 센다
        hour_index = days * 12 + (hour + 1) // 2
        result = calculate(current, time(hour, 30))
        assert result.day == STEMS[days % 10] + BRANCHES[days % 12], current
        assert result.hour == (
            STEMS[hour_index % 10] + BRANCHES[hour_index % 12]
        ), (current, hour)
        current += timedelta(days=37)
        checked += 1
    assert checked > 1900
