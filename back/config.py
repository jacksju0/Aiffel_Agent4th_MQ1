"""환경 변수와 경로. 경로는 실행 위치가 아니라 이 파일의 위치를 기준으로 찾는다."""

from pathlib import Path
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parent.parent
TEMPLATES_DIR = ROOT / "front" / "templates"
STATIC_DIR = ROOT / "front" / "static"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ROOT / ".env", extra="ignore")

    app_env: Literal["local", "production"] = "local"
