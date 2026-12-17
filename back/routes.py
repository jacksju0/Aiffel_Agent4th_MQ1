"""화면 주소 처리와 입력값 검사. 주소는 기술명세서 5장을 따른다."""

import re
from datetime import date, datetime, time, timedelta, timezone
from typing import Annotated

from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse, Response
from fastapi.templating import Jinja2Templates
from pydantic import AfterValidator

from back import auth
from back.auth import AuthRejected, AuthUnavailable, User, current_user, require_user
from back.config import TEMPLATES_DIR
from back.saju.calculator import SajuResult, calculate
from back.saju.interpreter import interpret

KST = timezone(timedelta(hours=9))  # 배포 서버의 시간대와 상관없이 한국 날짜를 쓴다
FIRST_BIRTH_DATE = date(1900, 2, 5)
GENDERS = {"female": "여성", "male": "남성"}
HANGUL = dict(zip("甲乙丙丁戊己庚辛壬癸子丑寅卯辰巳午未申酉戌亥", "갑을병정무기경신임계자축인묘진사오미신유술해"))

MAX_EMAIL_LENGTH = 254
MIN_PASSWORD_LENGTH = 8
MAX_PASSWORD_BYTES = 72  # Supabase가 쓰는 bcrypt의 한도
INVALID_EMAIL_MESSAGE = "이메일 주소를 올바르게 입력해 주세요."
EMAIL_TAKEN_MESSAGE = "이미 가입한 이메일입니다. 아래에서 로그인해 주세요."
PASSWORD_RULE_MESSAGE = "비밀번호는 8자 이상, 영문과 숫자를 모두 넣어 주세요."
LONG_PASSWORD_MESSAGE = "비밀번호가 너무 깁니다. 영문과 숫자로 72자까지 쓸 수 있습니다."
WRONG_LOGIN_MESSAGE = "이메일 또는 비밀번호가 맞지 않습니다."
UNAVAILABLE_MESSAGE = "지금은 로그인 서비스를 쓸 수 없습니다. 잠시 후 다시 시도해 주세요."
SIGNUP_REJECTIONS = {  # Supabase의 오류 코드별 안내
    "user_already_exists": ("email", EMAIL_TAKEN_MESSAGE),
    "email_exists": ("email", EMAIL_TAKEN_MESSAGE),
    "email_address_invalid": ("email", INVALID_EMAIL_MESSAGE),
    "validation_failed": ("email", INVALID_EMAIL_MESSAGE),
    "weak_password": ("password", PASSWORD_RULE_MESSAGE),
}


def require_encodable(text: str) -> str:
    """UTF-8로 바꿀 수 없는 글자는 화면과 Supabase로 보낼 때 500이 되므로 먼저 거절한다."""
    text.encode()  # UnicodeEncodeError는 ValueError이므로 422로 답한다
    return text


FormText = Annotated[str, Form(), AfterValidator(require_encodable)]

router = APIRouter()
templates = Jinja2Templates(directory=TEMPLATES_DIR)


@router.get("/")
def index(user: Annotated[User | None, Depends(current_user)]) -> RedirectResponse:
    return RedirectResponse("/saju" if user else "/login", status_code=303)


@router.get("/signup")
def show_signup(request: Request) -> HTMLResponse:
    return _account_page(request, "signup.html")


@router.post("/signup")
def sign_up(
    request: Request,
    email: FormText = "",
    password: FormText = "",
    password_confirm: FormText = "",
    agree: FormText = "",
) -> Response:
    email = email.strip()
    errors = check_signup(email, password, password_confirm, agree)
    if errors:
        return _account_page(request, "signup.html", email, errors, status_code=400)
    try:
        auth.sign_up(request, email, password)
    except AuthRejected as error:
        if error.code not in SIGNUP_REJECTIONS:  # 입력값이 아니라 Supabase 설정의 문제다
            raise AuthUnavailable from None
        field, message = SIGNUP_REJECTIONS[error.code]
        return _account_page(request, "signup.html", email, {field: message}, status_code=400)
    except AuthUnavailable:
        return _account_page(request, "signup.html", email, {"form": UNAVAILABLE_MESSAGE}, status_code=503)
    return RedirectResponse("/saju", status_code=303)


@router.get("/login")
def show_login(request: Request) -> HTMLResponse:
    return _account_page(request, "login.html")


@router.post("/login")
def log_in(
    request: Request,
    email: FormText = "",
    password: FormText = "",
) -> Response:
    email = email.strip()
    if not email or not password:
        errors = {"form": "이메일과 비밀번호를 모두 입력해 주세요."}
        return _account_page(request, "login.html", email, errors, status_code=400)
    wrong_login = {"form": WRONG_LOGIN_MESSAGE}
    if len(email) > MAX_EMAIL_LENGTH or len(password.encode()) > MAX_PASSWORD_BYTES:
        return _account_page(request, "login.html", email, wrong_login, status_code=400)
    try:
        auth.sign_in(request, email, password)
    except AuthRejected:
        return _account_page(request, "login.html", email, wrong_login, status_code=400)
    except AuthUnavailable:
        return _account_page(request, "login.html", email, {"form": UNAVAILABLE_MESSAGE}, status_code=503)
    return RedirectResponse("/saju", status_code=303)


@router.post("/logout")
def log_out(request: Request) -> RedirectResponse:
    auth.sign_out(request)
    return RedirectResponse("/login", status_code=303)


@router.get("/saju", dependencies=[Depends(require_user)])
def show_input(request: Request) -> HTMLResponse:
    return _input_page(request, values={}, errors={})


@router.post("/saju", dependencies=[Depends(require_user)])
def show_result(
    request: Request,
    birth_date: FormText = "",
    birth_time: FormText = "",
    time_unknown: FormText = "",
    gender: FormText = "",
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


def check_signup(email: str, password: str, password_confirm: str, agree: str) -> dict[str, str]:
    """항목별 안내를 돌려준다. 문제가 없으면 비어 있다."""
    errors = {}
    if len(email) > MAX_EMAIL_LENGTH or not re.fullmatch(r"[^@\s]+@[^@\s.]+(\.[^@\s.]+)+", email):
        errors["email"] = INVALID_EMAIL_MESSAGE
    # Supabase의 letters_digits 설정과 같은 규칙이다.
    if len(password) < MIN_PASSWORD_LENGTH or not (
        re.search("[A-Za-z]", password) and re.search("[0-9]", password)
    ):
        errors["password"] = PASSWORD_RULE_MESSAGE
    elif len(password.encode()) > MAX_PASSWORD_BYTES:
        errors["password"] = LONG_PASSWORD_MESSAGE
    if password != password_confirm:
        errors["password_confirm"] = "비밀번호가 서로 다릅니다."
    if agree != "yes":
        errors["agree"] = "동의해야 가입할 수 있습니다."
    return errors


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


def _account_page(
    request: Request,
    template: str,
    email: str = "",
    errors: dict[str, str] | None = None,
    status_code: int = 200,
) -> HTMLResponse:
    context = {"email": email, "errors": errors or {}}
    return templates.TemplateResponse(request, template, context, status_code=status_code)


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
