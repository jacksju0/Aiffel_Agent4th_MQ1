"""화면과 생년월일시 검사. 괄호 안의 ID는 최종 체크리스트의 항목이다."""

import asyncio
from datetime import timedelta
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from back import routes
from back.auth import User, current_user
from back.config import ROOT
from back.main import app

VALID_FORM = {"birth_date": "1990-10-10", "birth_time": "14:30", "gender": "female"}
REFERENCE_ONLY = "재미로 보는 참고용이며 중요한 결정의 근거로 쓰지 마세요"
RESULT_HEADING = "<h1>사주 결과</h1>"


@pytest.fixture
def client(monkeypatch):
    """로그인한 브라우저. 로그인 자체는 test_auth.py에서 검사한다."""
    monkeypatch.setitem(app.dependency_overrides, current_user, lambda: User(id="test-user"))
    return TestClient(app, headers={"origin": "http://localhost:8000"}, raise_server_exceptions=False)


def submit(client, **changes):
    """None으로 바꾼 항목은 보내지 않는다."""
    form = {key: value for key, value in (VALID_FORM | changes).items() if value is not None}
    return client.post("/saju", data=form)


def assert_rejected(response, message):
    assert response.status_code == 400
    assert message in response.text
    assert RESULT_HEADING not in response.text


def get_raw_path(path):
    """HTTP 클라이언트가 `..`을 정리하지 않도록 앱에 경로를 그대로 보낸다."""
    scope = {
        "type": "http",
        "http_version": "1.1",
        "method": "GET",
        "scheme": "http",
        "path": path.replace("%2e", "."),
        "raw_path": path.encode(),
        "query_string": b"",
        "headers": [],
        "server": ("localhost", 8000),
    }
    messages = []

    async def receive():
        return {"type": "http.request", "body": b"", "more_body": False}

    async def send(message):
        messages.append(message)

    asyncio.run(app(scope, receive, send))
    body = b"".join(message.get("body", b"") for message in messages)
    return messages[0]["status"], body.decode()


def test_healthz(client):
    response = client.get("/healthz")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


@pytest.mark.parametrize("path", ["/signup", "/login", "/saju", "/static/style.css", "/static/app.js"])
def test_pages_open(client, path):
    assert client.get(path).status_code == 200


def test_signup_shows_demo_notice_and_contact(client):  # D11
    response = client.get("/signup")
    assert "시연과 테스트용" in response.text
    assert "https://github.com/jacksju0/Aiffel_Agent4th_MQ1/issues" in response.text


def test_index_moves_to_input(client):
    response = client.get("/", follow_redirects=False)
    assert response.status_code == 303
    assert response.headers["location"] == "/saju"


def test_result_shows_everything(client):
    response = submit(client)
    assert response.status_code == 200
    for text in ["庚午", "경오", "丙戌", "병술", "戊申", "무신", "己未", "기미"]:
        assert text in response.text
    for text in ["오행 개수", "성격", "재물", "직업", "애정", "여성", REFERENCE_ONLY]:
        assert text in response.text


def test_unknown_time_shows_three_pillars_and_warning(client):
    response = submit(client, birth_date="2024-02-04", birth_time=None, time_unknown="yes")
    assert response.status_code == 200
    assert "시간 모름" in response.text
    assert "입춘이 들어 있어" in response.text
    assert REFERENCE_ONLY in response.text


def test_same_input_gives_same_result(client):  # A7
    first, second = submit(client), submit(client)
    assert first.status_code == 200
    assert first.text == second.text


@pytest.mark.parametrize(
    ("value", "message"),
    [
        (None, "생년월일을 입력해 주세요"),
        ("", "생년월일을 입력해 주세요"),
        ("생일", "생년월일을 입력해 주세요"),
        ("19901010", "생년월일을 입력해 주세요"),
        ("2023-02-29", "달력에 없는 날짜입니다"),
        ("2023-13-01", "달력에 없는 날짜입니다"),
    ],
)
def test_invalid_date_is_rejected(client, value, message):  # B18
    assert_rejected(submit(client, birth_date=value), message)


def test_date_out_of_range_is_rejected(client):  # B19
    tomorrow = routes.today_in_korea() + timedelta(days=1)
    for value in [tomorrow.isoformat(), "1900-02-04"]:
        assert_rejected(submit(client, birth_date=value), "오늘까지의 날짜를 입력해 주세요")


def test_first_and_last_dates_are_accepted(client):  # B20
    for value in [routes.today_in_korea().isoformat(), "1900-02-05"]:
        response = submit(client, birth_date=value)
        assert response.status_code == 200
        assert RESULT_HEADING in response.text


@pytest.mark.parametrize("value", ["25:00", "24:00", "12:60", "-1:30", "12:-5", "12:30:15", "정오"])
def test_invalid_time_is_rejected(client, value):  # B21
    assert_rejected(submit(client, birth_time=value), "00:00부터 23:59까지")


@pytest.mark.parametrize("value", [None, ""])
def test_missing_time_is_rejected(client, value):  # B22
    assert_rejected(submit(client, birth_time=value), "‘시간 모름’을 선택해 주세요")


def test_unknown_time_wins_over_entered_time(client):  # B23
    both = submit(client, time_unknown="yes")
    only_unknown = submit(client, birth_time=None, time_unknown="yes")
    assert both.status_code == 200
    assert both.text == only_unknown.text
    assert "己未" not in both.text


@pytest.mark.parametrize("value", [None, "", "other", "여성"])
def test_unknown_gender_is_rejected(client, value):  # B24
    assert_rejected(submit(client, gender=value), "성별을 선택해 주세요")


def test_rejected_input_is_escaped(client):
    response = submit(client, birth_date='"><script>alert(1)</script>')
    assert response.status_code == 400
    assert "<script>alert" not in response.text


def test_malformed_request_does_not_echo_input(client):
    response = client.post("/saju", files={"birth_date": ("secret-name.txt", b"secret-body")})
    assert response.status_code == 422
    assert "secret" not in response.text


@pytest.mark.parametrize("path", ["/.env", "/static/../.env", "/static/%2e%2e/.env", "/static/../../.env"])
def test_files_outside_static_are_hidden(path):  # C17
    status, body = get_raw_path(path)
    assert status == 404
    assert "페이지를 찾을 수 없습니다" in body


def test_static_does_not_serve_existing_files_outside():  # C17
    # .env가 없는 환경에서도 실제로 있는 파일로 막히는지 확인한다.
    assert (ROOT / "pyproject.toml").is_file()
    status, body = get_raw_path("/static/../../pyproject.toml")
    assert status == 404
    assert "saju-web" not in body


@pytest.mark.parametrize("path", ["/docs", "/redoc", "/openapi.json"])
def test_api_docs_are_off(client, path):  # C18
    assert client.get(path).status_code == 404


def test_server_error_hides_details(client, monkeypatch):  # C20
    def fail(*args):
        raise RuntimeError("sb_publishable_fake-key")

    monkeypatch.setattr(routes, "calculate", fail)
    response = submit(client)
    assert response.status_code == 500
    assert "일시적인 오류가 발생했습니다" in response.text
    for secret in ["sb_publishable", "RuntimeError", "Traceback", "routes.py", str(ROOT), Path(__file__).name]:
        assert secret not in response.text
