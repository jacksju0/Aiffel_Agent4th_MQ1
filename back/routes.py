"""화면 주소 처리와 생년월일시 입력값 검사. 주소는 기술명세서 5장을 따른다."""

import re
from datetime import date, datetime, time, timedelta, timezone
from typing import Annotated

from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates

from back.auth import require_user
from back.config import TEMPLATES_DIR
from back.saju.calculator import SajuResult, calculate
from back.saju.interpreter import interpret

KST = timezone(timedelta(hours=9))  # 배포 서버의 시간대와 상관없이 한국 날짜를 쓴다
FIRST_BIRTH_DATE = date(1900, 2, 5)
GENDERS = {"female": "여성", "male": "남성"}
HANGUL = dict(zip("甲乙丙丁戊己庚辛壬癸子丑寅卯辰巳午未申酉戌亥", "갑을병정무기경신임계자축인묘진사오미신유술해"))

router = APIRouter()
templates = Jinja2Templates(directory=TEMPLATES_DIR)


@router.get("/")
def index() -> RedirectResponse:
    return RedirectResponse("/saju", status_code=303)


@router.get("/signup")
def show_signup(request: Request) -> HTMLResponse:
    return templates.TemplateResponse(request, "signup.html")


@router.get("/login")
def show_login(request: Request) -> HTMLResponse:
    return templates.TemplateResponse(request, "login.html")


@router.get("/saju", dependencies=[Depends(require_user)])
def show_input(request: Request) -> HTMLResponse:
    return _input_page(request, values={}, errors={})


@router.post("/saju", dependencies=[Depends(require_user)])
def show_result(
    request: Request,
    birth_date: Annotated[str, Form()] = "",
    birth_time: Annotated[str, Form()] = "",
    time_unknown: Annotated[str, Form()] = "",
    gender: Annotated[str, Form()] = "",
) -> HTMLResponse:
    errors = {}
    parsed_date = parsed_time = None
    try:
        parsed_date = parse_birth_date(birth_date)
    except ValueError as error:
        errors["birth_date"] = str(error)
    if not time_unknown:
        try:
            parsed_time = parse_birth_time(birth_time)
        except ValueError as error:
            errors["birth_time"] = str(error)
    if gender not in GENDERS:
        errors["gender"] = "성별을 선택해 주세요."

    if errors:
        values = {
            "birth_date": birth_date,
            "birth_time": birth_time,
            "time_unknown": time_unknown,
            "gender": gender,
        }
        return _input_page(request, values, errors, status_code=400)

    result = calculate(parsed_date, parsed_time)
    context = {
        "birth_date": parsed_date,
        "birth_time": parsed_time,
        "gender": GENDERS[gender],
        "pillars": _pillars(result),
        "result": result,
        "interpretation": interpret(result),
    }
    return templates.TemplateResponse(request, "result.html", context)


def today_in_korea() -> date:
    return datetime.now(KST).date()


def parse_birth_date(text: str) -> date:
    """허용 범위의 날짜만 돌려준다. 아니면 화면에 보여 줄 안내를 담은 ValueError를 낸다."""
    if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", text):
        raise ValueError("생년월일을 입력해 주세요.")
    try:
        value = date.fromisoformat(text)
    except ValueError:
        raise ValueError("달력에 없는 날짜입니다.") from None
    if not FIRST_BIRTH_DATE <= value <= today_in_korea():
        raise ValueError("1900년 2월 5일부터 오늘까지의 날짜를 입력해 주세요.")
    return value


def parse_birth_time(text: str) -> time:
    if not text:
        raise ValueError("태어난 시간을 입력하거나 ‘시간 모름’을 선택해 주세요.")
    # 초나 시간대가 붙은 값, 24:00은 받지 않는다.
    if not re.fullmatch(r"([01][0-9]|2[0-3]):[0-5][0-9]", text):
        raise ValueError("태어난 시간은 00:00부터 23:59까지 입력해 주세요.")
    return time.fromisoformat(text)


def _input_page(
    request: Request, values: dict[str, str], errors: dict[str, str], status_code: int = 200
) -> HTMLResponse:
    context = {
        "values": values,
        "errors": errors,
        "genders": GENDERS,
        "first_date": FIRST_BIRTH_DATE,
        "last_date": today_in_korea(),
    }
    return templates.TemplateResponse(request, "input.html", context, status_code=status_code)


def _pillars(result: SajuResult) -> list[dict[str, str | None]]:
    named = [("연주", result.year), ("월주", result.month), ("일주", result.day), ("시주", result.hour)]
    return [
        {"name": name, "hanja": hanja, "hangul": hanja and "".join(HANGUL[c] for c in hanja)}
        for name, hanja in named
    ]
