"""앱 생성, 정적 파일, 오류 화면, /healthz."""

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException

from back.auth import refuse_fake_login_in_production
from back.config import STATIC_DIR, Settings
from back.routes import router, templates

ERROR_MESSAGES = {
    404: "페이지를 찾을 수 없습니다.",
    500: "일시적인 오류가 발생했습니다. 잠시 후 다시 시도해 주세요.",
}
DEFAULT_ERROR_MESSAGE = "요청을 처리할 수 없습니다."


def create_app(settings: Settings) -> FastAPI:
    refuse_fake_login_in_production(settings)

    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
    app.include_router(router)
    app.add_api_route("/healthz", healthz)
    app.add_exception_handler(HTTPException, show_http_error)
    app.add_exception_handler(RequestValidationError, show_invalid_request)
    app.add_exception_handler(Exception, show_server_error)
    return app


def healthz() -> dict[str, str]:
    return {"status": "ok"}


def show_http_error(request: Request, error: HTTPException) -> HTMLResponse:
    return _error_page(request, error.status_code, error.headers)


def show_invalid_request(request: Request, error: RequestValidationError) -> HTMLResponse:
    # FastAPI의 기본 응답은 입력값을 그대로 담으므로 쓰지 않는다.
    return _error_page(request, 422)


def show_server_error(request: Request, error: Exception) -> HTMLResponse:
    return _error_page(request, 500)


def _error_page(request: Request, status_code: int, headers=None) -> HTMLResponse:
    message = ERROR_MESSAGES.get(status_code, DEFAULT_ERROR_MESSAGE)
    return templates.TemplateResponse(
        request, "error.html", {"message": message}, status_code=status_code, headers=headers
    )


app = create_app(Settings())
