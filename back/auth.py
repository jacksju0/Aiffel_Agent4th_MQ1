"""임시 가짜 로그인. M4에서 Supabase 로그인으로 바꾼다."""

from dataclasses import dataclass

from back.config import Settings


@dataclass(frozen=True)
class User:
    id: str


def require_user() -> User:
    """항상 가짜 사용자를 돌려준다."""
    return User(id="fake-user")


def refuse_fake_login_in_production(settings: Settings) -> None:
    """누구나 들어올 수 있는 상태로 배포되지 않게 서버 시작을 막는다."""
    if settings.app_env == "production":
        raise RuntimeError("가짜 로그인 상태에서는 APP_ENV=production으로 시작할 수 없습니다.")
