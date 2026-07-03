from __future__ import annotations
import os
import pathlib

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

load_dotenv()

from server.routes import router  # noqa: E402 — after load_dotenv

app = FastAPI(title="Slide Maker API")

# In dev the Vue app runs on the Vite server (5173) and proxies /api here, but
# allow direct cross-origin calls too for flexibility.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)

# ── Serve the built SPA (prod / single-port local run) ──────────────────────
# When frontend/dist exists we serve it at / with an SPA fallback so a page
# reload on any route still loads index.html. In pure API/dev mode the dir is
# absent and only /api is served.
_DIST = pathlib.Path(__file__).resolve().parent.parent / "frontend" / "dist"

if _DIST.is_dir():
    app.mount("/assets", StaticFiles(directory=_DIST / "assets"), name="assets")

    @app.get("/")
    def _index() -> FileResponse:
        return FileResponse(_DIST / "index.html")

    @app.get("/{full_path:path}")
    def _spa_fallback(full_path: str) -> FileResponse:
        # Serve a real static file if it exists (e.g. favicon), else index.html.
        candidate = _DIST / full_path
        if full_path and candidate.is_file():
            return FileResponse(candidate)
        return FileResponse(_DIST / "index.html")


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "server.main:app",
        host=os.environ.get("HOST", "0.0.0.0"),
        port=int(os.environ.get("PORT", "8080")),
    )
