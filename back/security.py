"""Origin 검사와 보안 헤더."""

from fastapi import Request, Response

SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}
CSP = "default-src 'self'; frame-ancestors 'none'; base-uri 'self'; form-action 'self'"


def is_forged(request: Request) -> bool:
    """상태를 바꾸는 요청인데 우리 화면에서 보낸 것이 아니면 True."""
    if request.method in SAFE_METHODS:
        return False
    return request.headers.get("origin") != request.app.state.settings.app_base_url


def add_security_headers(request: Request, response: Response) -> None:
    response.headers["Content-Security-Policy"] = CSP
    response.headers["X-Content-Type-Options"] = "nosniff"
    # no-referrer로 바꾸면 브라우저가 우리 양식에도 Origin을 null로 보내 모두 403이 된다.
    response.headers["Referrer-Policy"] = "same-origin"
    if request.app.state.settings.is_production:
        response.headers["Strict-Transport-Security"] = "max-age=31536000"
    if not request.url.path.startswith("/static/"):
        response.headers["Cache-Control"] = "no-store"
