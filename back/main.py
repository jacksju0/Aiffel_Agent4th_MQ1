"""앱 생성, 정적 파일, 오류 화면, /healthz."""

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import HTMLResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException

from back.auth import AuthUnavailable, LoginRequired, apply_session_cookies
from back.config import STATIC_DIR, Settings, load_settings
from back.routes import UNAVAILABLE_MESSAGE, router, templates
from back.security import add_security_headers, is_forged

ERROR_MESSAGES = {
    403: "허용되지 않은 요청입니다. 처음 화면에서 다시 시도해 주세요.",
    404: "페이지를 찾을 수 없습니다.",
    500: "일시적인 오류가 발생했습니다. 잠시 후 다시 시도해 주세요.",
    503: UNAVAILABLE_MESSAGE,
}
DEFAULT_ERROR_MESSAGE = "요청을 처리할 수 없습니다."


def create_app(settings: Settings) -> FastAPI:
    # 끝의 /를 떼는 이동은 요청의 Host와 http를 그대로 써서 다른 주소로 보낼 수 있다.
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None, redirect_slashes=False)
    app.state.settings = settings
    app.middleware("http")(protect)
    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
    app.include_router(router)
    app.add_api_route("/healthz", healthz)
    app.add_exception_handler(HTTPException, show_http_error)
    app.add_exception_handler(RequestValidationError, show_invalid_request)
    app.add_exception_handler(LoginRequired, move_to_login)
    app.add_exception_handler(AuthUnavailable, show_auth_unavailable)
    app.add_exception_handler(Exception, show_server_error)
    return app


async def protect(request: Request, call_next) -> Response:
    response = _error_page(request, 403) if is_forged(request) else await call_next(request)
    _finish(request, response)
    return response


def healthz() -> dict[str, str]:
    return {"status": "ok"}


def show_http_error(request: Request, error: HTTPException) -> HTMLResponse:
    return _error_page(request, error.status_code, error.headers)


def show_invalid_request(request: Request, error: RequestValidationError) -> HTMLResponse:
    # FastAPI의 기본 응답은 입력값을 그대로 담으므로 쓰지 않는다.
    return _error_page(request, 422)


def move_to_login(request: Request, error: LoginRequired) -> RedirectResponse:
    return RedirectResponse("/login", status_code=303)


def show_auth_unavailable(request: Request, error: AuthUnavailable) -> HTMLResponse:
    return _error_page(request, 503)


def show_server_error(request: Request, error: Exception) -> HTMLResponse:
    response = _error_page(request, 500)
    _finish(request, response)  # 이 응답은 protect를 거치지 않는다
    return response


def _finish(request: Request, response: Response) -> None:
    apply_session_cookies(request, response)
    add_security_headers(request, response)


def _error_page(request: Request, status_code: int, headers=None) -> HTMLResponse:
    message = ERROR_MESSAGES.get(status_code, DEFAULT_ERROR_MESSAGE)
    return templates.TemplateResponse(
        request, "error.html", {"message": message}, status_code=status_code, headers=headers
    )


app = create_app(load_settings())
