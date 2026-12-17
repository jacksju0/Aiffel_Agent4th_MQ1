"""Origin 검사, 응답 헤더, 환경 변수. 괄호 안의 ID는 최종 체크리스트의 항목이다."""

import html

import pytest
from fastapi.testclient import TestClient

from back.auth import User, current_user
from back.config import Settings, load_settings
from back.main import app, create_app
from back.tests.conftest import ORIGIN

POST_PATHS = ["/signup", "/login", "/logout", "/saju"]
ENV_NAMES = ["APP_ENV", "APP_BASE_URL", "SUPABASE_URL", "SUPABASE_PUBLISHABLE_KEY"]


@pytest.fixture
def member(browser, monkeypatch):
    monkeypatch.setitem(app.dependency_overrides, current_user, lambda: User(id="test-user"))
    return browser


@pytest.mark.parametrize("path", POST_PATHS)
@pytest.mark.parametrize(
    "origin", ["https://evil.example", "null", "", "http://localhost:8000.evil.example", "http://127.0.0.1:8000"]
)
def test_post_from_other_site_is_refused(member, supabase, path, origin):  # C13
    response = member.post(path, headers={"origin": origin})
    assert response.status_code == 403
    assert "허용되지 않은 요청입니다" in response.text
    assert supabase.requests == []


@pytest.mark.parametrize("path", POST_PATHS)
def test_post_without_origin_is_refused(member, supabase, path):  # C14
    del member.headers["origin"]
    assert member.post(path).status_code == 403
    assert supabase.requests == []


def test_script_in_birth_date_is_shown_as_text(member):  # C15
    script = '"><script>alert(1)</script>'
    response = member.post("/saju", data={"birth_date": script})
    assert response.status_code == 400
    assert "<script>alert" not in response.text
    assert script in html.unescape(response.text)


@pytest.mark.parametrize("path", ["/login", "/signup", "/saju", "/no-such-page", "/static/app.js", "/"])
def test_security_headers(member, path):  # C23
    headers = member.get(path).headers
    assert headers["content-security-policy"] == (
        "default-src 'self'; frame-ancestors 'none'; base-uri 'self'; form-action 'self'"
    )
    assert headers["x-content-type-options"] == "nosniff"
    assert headers["referrer-policy"] == "same-origin"
    assert "strict-transport-security" not in headers


def test_security_headers_on_refused_and_failed_requests(member, monkeypatch):  # C23
    def fail(*args):
        raise RuntimeError

    monkeypatch.setattr("back.routes.calculate", fail)
    refused = member.post("/saju", headers={"origin": "https://evil.example"})
    form = {"birth_date": "1990-10-10", "time_unknown": "yes", "gender": "male"}
    failed = member.post("/saju", data=form)
    assert (refused.status_code, failed.status_code) == (403, 500)
    for response in [refused, failed]:
        assert "content-security-policy" in response.headers
        assert response.headers["cache-control"] == "no-store"


def test_logged_in_pages_are_not_cached(member):  # C24
    form = {"birth_date": "1990-10-10", "time_unknown": "yes", "gender": "male"}
    for response in [member.get("/saju"), member.post("/saju", data=form)]:
        assert response.status_code == 200
        assert response.headers["cache-control"] == "no-store"


def test_production_uses_secure_cookies_and_hsts(supabase):
    address = "https://saju.example"
    production = create_app(Settings(app_env="production", app_base_url=address + "/"))
    browser = TestClient(production, base_url=address, headers={"origin": address}, follow_redirects=False)
    supabase.add_user("user@example.com", "abcd1234")
    response = browser.post("/login", data={"email": "user@example.com", "password": "abcd1234"})
    assert response.status_code == 303
    for cookie in response.headers.get_list("set-cookie"):
        assert "; Secure" in cookie
    assert response.headers["strict-transport-security"] == "max-age=31536000"
    assert browser.post("/login", headers={"origin": ORIGIN}).status_code == 403


@pytest.mark.parametrize("name", ENV_NAMES)
def test_missing_setting_stops_start_and_names_it(monkeypatch, name):
    monkeypatch.setitem(Settings.model_config, "env_file", None)
    monkeypatch.delenv(name)
    with pytest.raises(SystemExit) as stopped:
        load_settings()
    message = str(stopped.value)
    assert message.endswith(f": {name}")
    assert "sb_publishable_test" not in message


@pytest.mark.parametrize(
    "address",
    ["", "saju.example", "https://Saju.example", "https://saju.example:443", "https://saju.example/app", "https://saju.example?x"],
)
def test_address_that_never_matches_origin_stops_start(monkeypatch, address):
    monkeypatch.setenv("APP_BASE_URL", address)
    with pytest.raises(SystemExit, match="APP_BASE_URL"):
        load_settings()


@pytest.mark.parametrize("key", ["", "sb_secret_test", "eyJhbGciOiJIUzI1NiJ9.service.role"])
def test_only_publishable_key_is_accepted(monkeypatch, key):
    monkeypatch.setenv("SUPABASE_PUBLISHABLE_KEY", key)
    with pytest.raises(SystemExit) as stopped:
        load_settings()
    assert not key or key not in str(stopped.value)


@pytest.mark.parametrize("path", ["/login/", "/signup/", "/saju/"])
def test_trailing_slash_does_not_redirect_to_requested_host(browser, path):
    response = browser.get(path, headers={"host": "evil.example"})
    assert response.status_code == 404
    assert "location" not in response.headers


@pytest.mark.parametrize(
    ("path", "field"),
    [("/login", "email"), ("/login", "password"), ("/signup", "email"), ("/signup", "password"), ("/saju", "birth_date")],
)
def test_text_that_cannot_be_encoded_is_refused(member, supabase, path, field):
    body = f'--X\r\nContent-Disposition: form-data; name="{field}"\r\n\r\n\\ud800\r\n--X--\r\n'
    headers = {"content-type": "multipart/form-data; boundary=X; charset=unicode_escape"}
    response = member.post(path, content=body, headers=headers)
    assert response.status_code == 422
    assert "요청을 처리할 수 없습니다" in response.text
    assert supabase.requests == []
