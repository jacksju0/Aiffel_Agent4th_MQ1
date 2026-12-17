"""가입, 로그인, 로그아웃, 로그인 확인. 괄호 안의 ID는 최종 체크리스트의 항목이다."""

import html

import httpx
import pytest
from fastapi.testclient import TestClient

from back import auth
from back.main import app
from back.tests.conftest import ORIGIN

EMAIL = "user@example.com"
PASSWORD = "abcd1234"
SIGNUP_FORM = {"email": EMAIL, "password": PASSWORD, "password_confirm": PASSWORD, "agree": "yes"}
SAJU_FORM = {"birth_date": "1990-10-10", "birth_time": "14:30", "gender": "female"}
WRONG_LOGIN = "이메일 또는 비밀번호가 맞지 않습니다"
TRY_LATER = "잠시 후 다시 시도해 주세요"
OUTAGES = [httpx.ConnectError("down"), httpx.ReadTimeout("slow"), (500, "unexpected_failure"), (503, None)]
TOO_MANY = (429, "over_request_rate_limit")
REJECTED_KEY = (401, None)


def sign_up(browser, **changes):
    """None으로 바꾼 항목은 보내지 않는다."""
    form = {key: value for key, value in (SIGNUP_FORM | changes).items() if value is not None}
    return browser.post("/signup", data=form)


def log_in(browser, email=EMAIL, password=PASSWORD):
    return browser.post("/login", data={"email": email, "password": password})


@pytest.fixture
def member(browser, supabase):
    """가입하고 로그인한 브라우저."""
    supabase.add_user(EMAIL, PASSWORD)
    assert_moves(log_in(browser), "/saju")
    supabase.requests.clear()
    return browser


def assert_moves(response, location):
    assert response.status_code == 303
    assert response.headers["location"] == location


def assert_logged_out(browser):
    assert not browser.cookies
    assert_moves(browser.get("/saju"), "/login")


def test_signup_logs_in(browser, supabase):
    assert_moves(sign_up(browser), "/saju")
    assert supabase.users == {EMAIL: PASSWORD}
    assert browser.get("/saju").status_code == 200


def test_signup_without_session_is_not_success(browser, supabase, monkeypatch):
    # Supabase에서 이메일 확인이 켜져 있으면 세션 없이 사용자만 온다.
    monkeypatch.setattr(supabase, "_session", lambda email: httpx.Response(200, json=supabase._user(email)))
    response = sign_up(browser)
    assert response.status_code == 503
    assert not browser.cookies


def test_wrong_email_and_wrong_password_look_the_same(browser, supabase):  # B1, B2
    supabase.add_user(EMAIL, PASSWORD)
    unknown_email = log_in(browser, email="nobody@example.com")
    wrong_password = log_in(browser, password="wrong1234")
    for response in [unknown_email, wrong_password]:
        assert response.status_code == 400
        assert WRONG_LOGIN in response.text
        assert "english detail" not in response.text
    assert unknown_email.text.replace("nobody@example.com", EMAIL) == wrong_password.text
    assert not browser.cookies


@pytest.mark.parametrize("form", [{"email": EMAIL}, {"email": EMAIL, "password": ""}, {"password": PASSWORD}, {}])
def test_login_needs_both_fields(browser, supabase, form):  # B3
    response = browser.post("/login", data=form)
    assert response.status_code == 400
    assert "이메일과 비밀번호를 모두 입력해 주세요" in response.text
    assert supabase.requests == []


@pytest.mark.parametrize("email", [None, "", "   ", "user", "user@", "@example.com", "user@example", "a b@example.com"])
def test_signup_rejects_invalid_email(browser, supabase, email):  # B4
    response = sign_up(browser, email=email)
    assert response.status_code == 400
    assert "이메일 주소를 올바르게 입력해 주세요" in response.text
    assert supabase.requests == []


def test_signup_with_existing_email_points_to_login(browser, supabase):  # B5
    supabase.add_user(EMAIL, "original1")
    response = sign_up(browser)
    assert response.status_code == 400
    assert "이미 가입한 이메일입니다" in response.text
    assert 'href="/login"' in response.text
    assert supabase.users == {EMAIL: "original1"}
    assert not browser.cookies


@pytest.mark.parametrize("password", [None, "", "abc1234", "abcdefgh", "12345678", "가나다라마바사1"])
def test_signup_rejects_weak_password(browser, supabase, password):  # B6
    response = sign_up(browser, password=password, password_confirm=password)
    assert response.status_code == 400
    assert "비밀번호는 8자 이상, 영문과 숫자를 모두 넣어 주세요" in response.text
    assert supabase.requests == []


def test_signup_explains_rule_when_supabase_rejects_password(browser, supabase, monkeypatch):  # B6
    body = {"code": "weak_password", "message": "english detail", "weak_password": {"reasons": ["length"]}}
    headers = {"x-supabase-api-version": "2024-01-01"}
    monkeypatch.setattr(supabase, "handle", lambda request: httpx.Response(422, headers=headers, json=body))
    response = sign_up(browser)
    assert response.status_code == 400
    assert "비밀번호는 8자 이상" in response.text
    assert "english detail" not in response.text


@pytest.mark.parametrize(
    ("changes", "message"),
    [
        ({"password_confirm": "abcd12345"}, "비밀번호가 서로 다릅니다"),
        ({"password_confirm": None}, "비밀번호가 서로 다릅니다"),
        ({"agree": None}, "동의해야 가입할 수 있습니다"),
        ({"agree": "no"}, "동의해야 가입할 수 있습니다"),
    ],
)
def test_signup_needs_confirmation_and_agreement(browser, supabase, changes, message):  # B7
    response = sign_up(browser, **changes)
    assert response.status_code == 400
    assert message in response.text
    assert supabase.requests == []


def test_spaces_around_email_are_removed(browser, supabase):  # B8
    assert_moves(sign_up(browser, email=f"  {EMAIL} "), "/saju")
    assert list(supabase.users) == [EMAIL]
    assert_moves(log_in(browser, email=f" {EMAIL}  "), "/saju")


def test_very_long_values_are_rejected(browser, supabase):  # B9
    long_email, long_password = "a" * 10_000 + "@example.com", "a1" * 5_000
    assert sign_up(browser, email=long_email).status_code == 400
    assert sign_up(browser, password=long_password, password_confirm=long_password).status_code == 400
    assert log_in(browser, email=long_email).status_code == 400
    assert log_in(browser, password=long_password).status_code == 400
    assert supabase.requests == []


def test_rejected_signup_does_not_return_passwords(browser):
    assert PASSWORD not in sign_up(browser, agree=None).text


@pytest.mark.parametrize("method", ["GET", "POST"])
def test_saju_needs_login(browser, supabase, method):  # B11, C6
    response = browser.request(method, "/saju", data=SAJU_FORM if method == "POST" else None)
    assert_moves(response, "/login")
    assert "사주 결과" not in response.text
    assert "庚午" not in response.text
    assert supabase.requests == []


def test_index_follows_login_state(browser, supabase):
    assert_moves(browser.get("/"), "/login")
    supabase.add_user(EMAIL, PASSWORD)
    log_in(browser)
    assert_moves(browser.get("/"), "/saju")


@pytest.mark.parametrize("path", ["/login", "/signup"])
def test_account_pages_open_while_logged_in(member, path):  # B13
    assert member.get(path).status_code == 200
    assert member.get("/saju").status_code == 200


@pytest.mark.parametrize(("path", "status"), [("/no-such-page", 404), ("/logout", 405)])
def test_wrong_address_keeps_login(member, path, status):  # B15
    response = member.get(path)
    assert response.status_code == status
    assert "처음으로" in response.text
    assert member.get("/saju").status_code == 200


@pytest.mark.parametrize("method", ["GET", "POST"])
def test_expired_login_is_renewed(member, supabase, method):  # B17
    old_tokens = dict(member.cookies)
    supabase.expire_access_tokens()
    response = member.request(method, "/saju", data=SAJU_FORM if method == "POST" else None)
    assert response.status_code == 200
    assert supabase.requests == ["user", "token"]
    assert member.cookies["access_token"] != old_tokens["access_token"]
    assert member.cookies["refresh_token"] != old_tokens["refresh_token"]
    assert member.get("/saju").status_code == 200


def test_renewed_tokens_are_sent_with_redirect(member, supabase):  # B17
    supabase.expire_access_tokens()
    response = member.get("/")
    assert_moves(response, "/saju")
    assert len(response.headers.get_list("set-cookie")) == 2


def test_renewed_tokens_are_sent_with_server_error(member, supabase, monkeypatch):  # B17
    def fail(*args):
        raise RuntimeError

    monkeypatch.setattr("back.routes.calculate", fail)
    supabase.expire_access_tokens()
    response = member.post("/saju", data=SAJU_FORM)
    assert response.status_code == 500
    assert len(response.headers.get_list("set-cookie")) == 2


def test_login_that_cannot_be_renewed_ends(member, supabase):  # B17
    supabase.expire_access_tokens()
    supabase.sessions.clear()
    assert_moves(member.get("/saju"), "/login")
    assert_logged_out(member)


@pytest.mark.parametrize("failure", [*OUTAGES, TOO_MANY])
@pytest.mark.parametrize("submit", [sign_up, log_in])
def test_outage_is_explained_on_form(browser, supabase, submit, failure):  # B25, B26
    supabase.failure = failure
    response = submit(browser)
    assert response.status_code == 503
    assert TRY_LATER in response.text
    assert "english detail" not in response.text
    assert EMAIL in response.text


@pytest.mark.parametrize("failure", [*OUTAGES, TOO_MANY, REJECTED_KEY])
def test_outage_does_not_end_login(member, supabase, failure):  # B25, B26
    supabase.failure = failure
    response = member.get("/saju")
    assert response.status_code == 503
    assert TRY_LATER in response.text
    supabase.failure = None
    assert member.get("/saju").status_code == 200


@pytest.mark.parametrize("failure", [*OUTAGES, TOO_MANY])
def test_outage_during_renewal_does_not_end_login(member, supabase, failure):  # B17, B25, B26
    supabase.expire_access_tokens()
    supabase.failure, supabase.failing_path = failure, "token"
    response = member.get("/saju")
    assert supabase.requests == ["user", "token"]
    assert response.status_code == 503
    assert TRY_LATER in response.text
    assert "set-cookie" not in response.headers
    supabase.failure = None
    assert member.get("/saju").status_code == 200


def test_unreadable_answer_is_not_logged(browser, supabase, monkeypatch, caplog):
    broken = {"access_token": "leaked-token", "refresh_token": "leaked-token", "user": {"email": EMAIL}}
    monkeypatch.setattr(supabase, "handle", lambda request: httpx.Response(200, json=broken))
    assert log_in(browser).status_code == 503
    assert "leaked-token" not in caplog.text
    assert EMAIL not in caplog.text


@pytest.mark.parametrize("submit", [sign_up, log_in])
def test_rejected_server_key_is_not_blamed_on_user(browser, supabase, submit):
    supabase.failure = REJECTED_KEY
    response = submit(browser)
    assert response.status_code == 503
    assert TRY_LATER in response.text


def test_logout_ends_session(member, supabase):
    assert_moves(member.post("/logout"), "/login")
    assert supabase.sessions == {}
    assert_logged_out(member)


def test_logout_ends_expired_session(member, supabase):
    supabase.expire_access_tokens()
    assert_moves(member.post("/logout"), "/login")
    assert supabase.sessions == {}
    assert_logged_out(member)


@pytest.mark.parametrize("failure", [*OUTAGES, TOO_MANY, (403, "bad_jwt")])
def test_logout_clears_cookies_when_supabase_fails(member, supabase, failure):
    supabase.failure = failure
    response = member.post("/logout")
    assert_moves(response, "/login")
    assert len(response.headers.get_list("set-cookie")) == 2
    supabase.failure = None
    assert_logged_out(member)


def test_logout_without_login(browser):
    assert_moves(browser.post("/logout"), "/login")


@pytest.mark.parametrize("value", ["anything", "a.b.c", "", "한글", "a\tb", "a" * 3000])
def test_made_up_cookies_are_rejected(browser, supabase, value):  # C7
    cookie = f"access_token={value}; refresh_token={value}".encode()
    response = browser.get("/saju", headers={"cookie": cookie})
    assert_moves(response, "/login")


def test_changed_cookies_are_rejected(member):  # C7
    changed = "; ".join(f"{name}={value}x" for name, value in member.cookies.items())
    member.cookies.clear()
    assert_moves(member.get("/saju", headers={"cookie": changed}), "/login")


def test_users_do_not_share_client(supabase, monkeypatch):  # C10
    clients = []
    original = auth.create_client

    def record(url, key, options):
        assert not options.persist_session
        assert not options.auto_refresh_token
        clients.append(original(url, key, options))
        return clients[-1]

    monkeypatch.setattr(auth, "create_client", record)
    first, second = (
        TestClient(app, headers={"origin": ORIGIN}, follow_redirects=False) for _ in range(2)
    )
    calls = [
        lambda: sign_up(first, email="first@example.com"),
        lambda: sign_up(second, email="second@example.com"),
        lambda: log_in(second, email="second@example.com"),
        lambda: first.get("/saju"),
        lambda: second.get("/saju"),
        lambda: first.post("/logout"),
    ]
    for count, call in enumerate(calls, start=1):
        assert call().status_code in (200, 303)
        assert len(set(map(id, clients))) == count  # 호출할 때마다 새로 만든다

    assert_logged_out(first)
    assert second.get("/saju").status_code == 200


def test_login_cookie_attributes(browser, supabase):  # C12
    supabase.add_user(EMAIL, PASSWORD)
    cookies = log_in(browser).headers.get_list("set-cookie")
    assert [cookie.split("=")[0] for cookie in cookies] == ["access_token", "refresh_token"]
    for cookie in cookies:
        attributes = {part.strip().lower() for part in cookie.split(";")[1:]}
        assert attributes == {"httponly", "samesite=lax", "max-age=604800", "path=/"}


def test_script_in_email_is_shown_as_text(browser, supabase):  # C15
    script = '"><script>alert(1)</script>'
    for response in [sign_up(browser, email=script), log_in(browser, email=script)]:
        assert response.status_code == 400
        assert "<script>alert" not in response.text
        assert script in html.unescape(response.text)


def test_login_ignores_next_address(browser, supabase):  # C19
    supabase.add_user(EMAIL, PASSWORD)
    path = "/login?next=https://example.com"
    assert "https://example.com" not in browser.get(path).text
    assert_moves(browser.post(path, data={"email": EMAIL, "password": PASSWORD}), "/saju")
