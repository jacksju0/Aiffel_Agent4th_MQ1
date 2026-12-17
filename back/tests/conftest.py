"""테스트용 환경 변수와 가짜 Supabase. 실제 Supabase에는 요청을 보내지 않는다."""

import json
import os

# back.main을 불러오기 전에 정한다. 환경 변수가 .env보다 우선한다.
os.environ["APP_ENV"] = "local"
os.environ["APP_BASE_URL"] = "http://localhost:8000"
os.environ["SUPABASE_URL"] = "https://supabase.test"
os.environ["SUPABASE_PUBLISHABLE_KEY"] = "sb_publishable_test"

import httpx
import pytest
from fastapi.testclient import TestClient

from back.main import app

ORIGIN = "http://localhost:8000"


class FakeSupabase:
    """Supabase Auth의 응답을 흉내 낸다. 오류 코드와 상태는 실제 응답에서 확인한 값이다."""

    def __init__(self):
        self.users = {}  # 이메일 → 비밀번호
        self.sessions = {}  # refresh token → 이메일
        self.access_tokens = {}  # access token → refresh token
        self.requests = []
        self.failing_path = None  # 정하면 그 주소만 failure로 답한다
        self.failure = None  # 예외를 넣으면 응답하지 않고, (상태, 코드)를 넣으면 그 오류로 답한다
        self._count = 0

    def add_user(self, email, password):
        self.users[email] = password

    def expire_access_tokens(self):
        self.access_tokens.clear()

    def handle(self, request):
        path = request.url.path.removeprefix("/auth/v1/")
        self.requests.append(path)
        assert request.url.host == "supabase.test"
        if self.failure and self.failing_path in (None, path):
            if isinstance(self.failure, Exception):
                raise self.failure
            return self._error(*self.failure)
        body = json.loads(request.content) if request.content else {}
        token = request.headers.get("authorization", "").removeprefix("Bearer ")
        if path == "signup":
            if body["email"] in self.users:
                return self._error(422, "user_already_exists")
            self.add_user(body["email"], body["password"])
            return self._session(body["email"])
        if path == "token" and request.url.params["grant_type"] == "password":
            if self.users.get(body["email"]) != body["password"]:
                return self._error(400, "invalid_credentials")
            return self._session(body["email"])
        if path == "token":
            email = self.sessions.pop(body["refresh_token"], None)
            return self._session(email) if email else self._error(400, "refresh_token_not_found")
        refresh_token = self.access_tokens.get(token)
        if refresh_token not in self.sessions:
            return self._error(403, "bad_jwt")
        if path == "user":
            return httpx.Response(200, json=self._user(self.sessions[refresh_token]))
        if path == "logout":
            assert request.url.params["scope"] == "local"
            del self.sessions[refresh_token]
            return httpx.Response(204)
        raise AssertionError(f"예상하지 못한 요청: {path}")

    def _session(self, email):
        self._count += 1
        access_token, refresh_token = f"access-{self._count}", f"refresh-{self._count}"
        self.sessions[refresh_token] = email
        self.access_tokens[access_token] = refresh_token
        return httpx.Response(
            200,
            json={
                "access_token": access_token,
                "refresh_token": refresh_token,
                "token_type": "bearer",
                "expires_in": 3600,
                "user": self._user(email),
            },
        )

    def _user(self, email):
        return {
            "id": f"id-of-{email}",
            "email": email,
            "aud": "authenticated",
            "app_metadata": {},
            "user_metadata": {},
            "created_at": "2026-01-01T00:00:00Z",
        }

    def _error(self, status, code):
        headers = {"x-supabase-api-version": "2024-01-01"}
        return httpx.Response(status, headers=headers, json={"code": code, "message": "english detail"})


@pytest.fixture
def supabase(monkeypatch):
    fake = FakeSupabase()
    # TestClient는 다른 전송 방식을 쓰므로 Supabase로 가는 요청만 바뀐다.
    monkeypatch.setattr(httpx.HTTPTransport, "handle_request", lambda self, request: fake.handle(request))
    return fake


@pytest.fixture
def browser(supabase):
    """로그인하지 않은 브라우저. 이동 응답을 따라가지 않는다."""
    return TestClient(
        app,
        base_url=ORIGIN,
        headers={"origin": ORIGIN},
        follow_redirects=False,
        raise_server_exceptions=False,
    )
