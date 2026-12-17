"""환경 변수와 경로. 경로는 실행 위치가 아니라 이 파일의 위치를 기준으로 찾는다."""

import re
from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr, ValidationError, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parent.parent
TEMPLATES_DIR = ROOT / "front" / "templates"
STATIC_DIR = ROOT / "front" / "static"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ROOT / ".env", extra="ignore")

    # 기본값을 두지 않는다. 배포에서 빠뜨리면 쿠키의 Secure가 조용히 꺼지기 때문이다.
    app_env: Literal["local", "production"]
    # 브라우저가 보내는 Origin과 글자까지 같아야 하므로 대문자와 기본 포트는 받지 않는다.
    app_base_url: str = Field(pattern=r"^https?://[a-z0-9.-]+(:[0-9]+)?/?$")
    supabase_url: str = Field(pattern=r"^https?://[^/]+/?$")
    supabase_publishable_key: SecretStr

    @field_validator("app_base_url")
    @classmethod
    def match_origin_format(cls, value: str) -> str:
        value = value.rstrip("/")  # Origin에는 끝의 /가 없다
        if re.fullmatch(r"http://.+:80|https://.+:443", value):
            raise ValueError("기본 포트는 적지 않습니다.")
        return value

    @field_validator("supabase_publishable_key")
    @classmethod
    def allow_only_publishable_key(cls, value: SecretStr) -> SecretStr:
        if not value.get_secret_value().startswith("sb_publishable_"):
            raise ValueError("publishable 키가 아닙니다.")
        return value

    @property
    def is_production(self) -> bool:
        return self.app_env == "production"


def load_settings() -> Settings:
    """잘못된 환경 변수가 있으면 값은 빼고 이름만 알린 뒤 끝낸다."""
    try:
        return Settings()
    except ValidationError as error:
        names = ", ".join(str(item["loc"][0]).upper() for item in error.errors())
    raise SystemExit(f"환경 변수가 없거나 형식이 맞지 않습니다: {names}")
