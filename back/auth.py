"""Supabase Auth 호출, 로그인 쿠키, 로그인 확인."""

import logging
import re
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from typing import Annotated, Any

from fastapi import Depends, Request, Response
from pydantic import ValidationError
from supabase import ClientOptions, create_client
from supabase_auth import Session, SyncGoTrueClient
from supabase_auth.errors import AuthError, AuthRetryableError, AuthUnknownError

ACCESS_COOKIE = "access_token"
REFRESH_COOKIE = "refresh_token"
COOKIE_MAX_AGE = 7 * 24 * 60 * 60

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class User:
    id: str


class LoginRequired(Exception):
    """로그인 화면으로 보내야 한다."""


class AuthUnavailable(Exception):
    """사용자 탓이 아닌 이유로 Supabase를 쓸 수 없다. 잠시 후 다시 시도해야 한다."""


class AuthRejected(Exception):
    """Supabase가 입력값이나 토큰을 거절했다."""

    def __init__(self, code: str | None) -> None:
        super().__init__(code)
        self.code = code


def sign_up(request: Request, email: str, password: str) -> None:
    with _auth_client(request) as auth:
        session = _call(auth.sign_up, {"email": email, "password": password}).session
    if session is None:  # Supabase에서 이메일 확인이 켜져 있으면 세션이 오지 않는다
        logger.error("가입 응답에 세션이 없습니다. Supabase의 Confirm email 설정을 확인하세요.")
        raise AuthUnavailable
    request.state.session = session


def sign_in(request: Request, email: str, password: str) -> None:
    with _auth_client(request) as auth:
        request.state.session = _call(
            auth.sign_in_with_password, {"email": email, "password": password}
        ).session


def sign_out(request: Request) -> None:
    """현재 세션만 끝낸다. Supabase 호출이 실패해도 쿠키는 지워진다."""
    access_token, refresh_token = _token(request, ACCESS_COOKIE), _token(request, REFRESH_COOKIE)
    request.state.session = None
    try:
        with _auth_client(request) as auth:
            try:
                if not access_token:
                    raise AuthRejected(None)
                _call(auth.admin.sign_out, access_token, "local")
            except AuthRejected:
                # 만료된 access token으로는 세션을 끝낼 수 없다. 그대로 두면 refresh token이 살아 있다.
                if refresh_token:
                    session = _call(auth.refresh_session, refresh_token).session
                    _call(auth.admin.sign_out, session.access_token, "local")
    except AuthRejected:
        pass  # 이미 끝난 세션이다
    except Exception as error:
        logger.warning("Supabase 로그아웃에 실패했습니다: %s", type(error).__name__)


def current_user(request: Request) -> User | None:
    """쿠키로 로그인한 사용자를 찾는다. 만료됐으면 한 번 갱신한다."""
    if not {ACCESS_COOKIE, REFRESH_COOKIE} & request.cookies.keys():
        return None
    access_token, refresh_token = _token(request, ACCESS_COOKIE), _token(request, REFRESH_COOKIE)
    with _auth_client(request) as auth:
        if access_token:
            try:
                return User(id=_call(auth.get_user, access_token).user.id)
            except AuthRejected:
                pass
        if refresh_token:
            try:
                session = _call(auth.refresh_session, refresh_token).session
            except AuthRejected:
                pass
            else:
                request.state.session = session
                return User(id=session.user.id)
    request.state.session = None
    return None


def require_user(user: Annotated[User | None, Depends(current_user)]) -> User:
    if user is None:
        raise LoginRequired
    return user


def apply_session_cookies(request: Request, response: Response) -> None:
    """이 요청에서 세션이 바뀌었으면 응답에 쿠키를 담거나 지운다."""
    if not hasattr(request.state, "session"):
        return
    session: Session | None = request.state.session
    attributes = {
        "path": "/",
        "httponly": True,
        "samesite": "lax",
        "secure": request.app.state.settings.is_production,
    }
    if session is None:
        response.delete_cookie(ACCESS_COOKIE, **attributes)
        response.delete_cookie(REFRESH_COOKIE, **attributes)
    else:
        response.set_cookie(ACCESS_COOKIE, session.access_token, max_age=COOKIE_MAX_AGE, **attributes)
        response.set_cookie(REFRESH_COOKIE, session.refresh_token, max_age=COOKIE_MAX_AGE, **attributes)


@contextmanager
def _auth_client(request: Request) -> Iterator[SyncGoTrueClient]:
    """SDK가 세션을 메모리에 보관하므로 호출마다 새로 만든다. 함께 쓰면 사용자끼리 섞인다."""
    settings = request.app.state.settings
    client = create_client(
        settings.supabase_url,
        settings.supabase_publishable_key.get_secret_value(),
        ClientOptions(persist_session=False, auto_refresh_token=False),
    )
    with client.auth as auth:
        yield auth


def _call(method: Callable[..., Any], *args: Any) -> Any:
    try:
        return method(*args)
    except AuthError as error:
        status = getattr(error, "status", None)
        # 응답 없음은 AuthRetryableError, JSON이 아닌 오류 응답은 AuthUnknownError로 온다.
        is_outage = isinstance(error, (AuthRetryableError, AuthUnknownError))
        # 401은 사용자가 아니라 이 서버의 publishable 키가 거절된 것이다. 잘못된 토큰은 403으로 온다.
        if is_outage or status in (401, 429) or (status or 0) >= 500:
            raise AuthUnavailable from None
        raise AuthRejected(error.code) from None
    except ValidationError:  # 오류 문구에 토큰과 이메일이 들어가므로 로그에 남기지 않는다
        raise AuthUnavailable from None


def _token(request: Request, cookie: str) -> str | None:
    """토큰에 쓰이지 않는 글자가 있으면 없는 것으로 본다. HTTP 헤더에 그대로 넣기 때문이다."""
    value = request.cookies.get(cookie, "")
    return value if re.fullmatch(r"[A-Za-z0-9._-]+", value) else None
