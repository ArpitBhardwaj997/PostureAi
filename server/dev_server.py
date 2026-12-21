"""Optional local server that serves the web app on http://localhost:8000 for development.

The web app does not need it: it also works from any static HTTPS host. This server only
listens on 127.0.0.1 and rejects requests whose Host header is not localhost.

    python server/dev_server.py [--port 8000]
"""
import argparse
import mimetypes
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from fastapi import FastAPI, Request  # noqa: E402
from fastapi.middleware.trustedhost import TrustedHostMiddleware  # noqa: E402
from fastapi.staticfiles import StaticFiles  # noqa: E402

from python_core.config import THRESHOLDS  # noqa: E402

# Some systems (notably Windows) do not know these types; browsers refuse modules/wasm without them.
mimetypes.add_type("application/wasm", ".wasm")
mimetypes.add_type("text/javascript", ".js")
mimetypes.add_type("text/javascript", ".mjs")

WEB_DIR = ROOT / "web"


def create_app() -> FastAPI:
    app = FastAPI(title="PostureAI local server", docs_url=None, redoc_url=None, openapi_url=None)
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1"])

    @app.middleware("http")
    async def security_headers(request: Request, call_next):
        response = await call_next(request)
        response.headers["Permissions-Policy"] = "camera=(self), microphone=()"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "no-referrer"
        return response

    @app.get("/api/health")
    def health():
        return {"status": "ok", "app": "PostureAI", "local_only": True}

    @app.get("/api/thresholds")
    def thresholds():
        return THRESHOLDS

    app.mount("/", StaticFiles(directory=WEB_DIR, html=True), name="web")
    return app


app = create_app()

if __name__ == "__main__":
    import uvicorn

    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    print(f"PostureAI web app: http://localhost:{args.port}  (Ctrl+C to stop)")
    uvicorn.run(app, host="127.0.0.1", port=args.port, log_level="warning")
