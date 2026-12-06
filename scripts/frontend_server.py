"""Frontend server on :3000 that serves static assets AND proxies /api/* to :8000 (fixes forwarded tunnel URLs)."""

from __future__ import annotations

from pathlib import Path
import httpx
from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, Response, StreamingResponse
import uvicorn


ROOT = Path(__file__).resolve().parent.parent
FRONTEND_DIR = ROOT / "frontend"
BACKEND_ORIGIN = "http://127.0.0.1:8000"

proxy_app = FastAPI(title="Reality Check Frontend + API Proxy")


@proxy_app.api_route("/api/{path:path}", methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"])
async def proxy_api(path: str, request: Request) -> Response:
    url = f"{BACKEND_ORIGIN}/api/{path}"
    if request.url.query:
        url = f"{url}?{request.url.query}"

    headers = {
        k: v
        for k, v in request.headers.items()
        if k.lower() not in {"host", "content-length", "connection"}
    }
    body = await request.body()

    if path.endswith("stream"):
        client = httpx.AsyncClient(trust_env=False, timeout=None)
        req = client.build_request(request.method, url, headers=headers, content=body)
        resp = await client.send(req, stream=True)

        async def _iter():
            try:
                async for chunk in resp.aiter_raw():
                    yield chunk
            finally:
                await resp.aclose()
                await client.aclose()

        resp_headers = {k: v for k, v in resp.headers.items() if k.lower() not in {"content-length", "transfer-encoding", "connection"}}
        return StreamingResponse(_iter(), status_code=resp.status_code, headers=resp_headers, media_type=resp.headers.get("content-type"))

    async with httpx.AsyncClient(trust_env=False, timeout=180.0) as client:
        resp = await client.request(request.method, url, headers=headers, content=body)
        resp_headers = {k: v for k, v in resp.headers.items() if k.lower() not in {"content-length", "transfer-encoding", "content-encoding", "connection"}}
        return Response(content=resp.content, status_code=resp.status_code, headers=resp_headers, media_type=resp.headers.get("content-type"))


@proxy_app.get("/")
def root() -> FileResponse:
    return FileResponse(str(FRONTEND_DIR / "index.html"))


@proxy_app.get("/{file_path:path}")
def static_file(file_path: str) -> Response:
    target = (FRONTEND_DIR / file_path).resolve()
    if target.is_file() and str(target).startswith(str(FRONTEND_DIR.resolve())):
        return FileResponse(str(target))
    return FileResponse(str(FRONTEND_DIR / "index.html"))


if __name__ == "__main__":
    uvicorn.run(proxy_app, host="0.0.0.0", port=3000)
