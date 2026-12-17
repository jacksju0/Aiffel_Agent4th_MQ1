"""생년월일시로 네 기둥과 오행 개수를 계산한다. 규칙은 기술명세서 4장을 따른다."""

from dataclasses import dataclass
from datetime import date, datetime, time, timedelta

from lunar_python import Lunar, Solar

# lunar-python의 절기 시각은 중국 표준시(UTC+8)다. 한국 시각에서 1시간을 빼야 같은 기준이 된다.
KST_TO_CST = timedelta(hours=-1)

ELEMENT_CHARACTERS = {
    "목": "甲乙寅卯",
    "화": "丙丁巳午",
    "토": "戊己辰戌丑未",
    "금": "庚辛申酉",
    "수": "壬癸亥子",
}

YEAR_AND_MONTH_WARNING = (
    "태어난 날에 입춘이 들어 있어, 태어난 시간에 따라 연주와 월주가 달라질 수 있습니다."
)
MONTH_WARNING = (
    "태어난 날에 절기가 들어 있어, 태어난 시간에 따라 월주가 달라질 수 있습니다."
)


@dataclass(frozen=True)
class SajuResult:
    """기둥은 "甲子"처럼 천간과 지지를 붙인 두 글자다."""

    year: str
    month: str
    day: str
    hour: str | None  # 시간을 모르면 None
    elements: dict[str, int]  # 키는 목, 화, 토, 금, 수
    warnings: list[str]


def calculate(birth_date: date, birth_time: time | None) -> SajuResult:
    """한국 표준시로 입력한 생년월일시의 사주를 계산한다."""
    moment = datetime.combine(birth_date, birth_time or time(12, 0))
    year, month = _year_and_month(moment)

    lunar = _to_lunar(moment)
    day = lunar.getDayInGanZhi()
    hour = None if birth_time is None else lunar.getTimeInGanZhi()

    characters = year + month + day + (hour or "")
    elements = {
        name: sum(character in members for character in characters)
        for name, members in ELEMENT_CHARACTERS.items()
    }
    warnings = _unknown_time_warnings(birth_date) if birth_time is None else []
    return SajuResult(year, month, day, hour, elements, warnings)


def _to_lunar(moment: datetime) -> Lunar:
    return Solar.fromYmdHms(
        moment.year, moment.month, moment.day, moment.hour, moment.minute, moment.second
    ).getLunar()


def _year_and_month(moment: datetime) -> tuple[str, str]:
    lunar = _to_lunar(moment + KST_TO_CST)
    return lunar.getYearInGanZhiExact(), lunar.getMonthInGanZhiExact()


def _unknown_time_warnings(birth_date: date) -> list[str]:
    """하루의 처음과 끝에서 연주나 월주가 다르면 안내한다."""
    first_year, first_month = _year_and_month(datetime.combine(birth_date, time.min))
    last_year, last_month = _year_and_month(datetime.combine(birth_date, time.max))
    if first_year != last_year:
        return [YEAR_AND_MONTH_WARNING]
    if first_month != last_month:
        return [MONTH_WARNING]
    return []
