"""Serves the phone app (a PWA built from app/ with `npm run build:web`) from the cloud server.

Serving it from the server's own address means the phone talks to one origin:
no cross-site requests, and the sign-in cookie can be Strict and HttpOnly.
"""

from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, Response

from .config import Settings

PACKAGED = Path(__file__).resolve().parent / "web"

# Only the app's own files; audio and pictures it makes itself (blob:, data:); no other sites.
CSP = ("default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; "
       "media-src 'self' blob:; connect-src 'self'; font-src 'self' data:; worker-src 'self'; "
       "manifest-src 'self'; object-src 'none'; base-uri 'self'; frame-ancestors 'none'; form-action 'self'")


def web_dir(settings: Settings) -> Path | None:
    folder = Path(settings.web_dir) if settings.web_dir else PACKAGED
    return folder if (folder / "index.html").is_file() else None


def mount_web_app(app: FastAPI, settings: Settings) -> None:
    folder = web_dir(settings)
    if folder is None:
        return
    root = folder.resolve()

    @app.get("/{path:path}", include_in_schema=False)
    def web(path: str, request: Request) -> Response:
        if path.startswith("v1/") or path == "v1":
            raise HTTPException(404)
        target = (root / path).resolve() if path else root / "index.html"
        if not target.is_relative_to(root) or not target.is_file():
            # Screens are drawn by the app: any other address opens the app.
            target = root / "index.html"
        response = FileResponse(target)
        name = target.name
        if name in ("index.html", "sw.js", "registerSW.js", "manifest.webmanifest") or name.startswith("workbox-"):
            response.headers["Cache-Control"] = "no-cache"
        elif target.parent.name == "assets":
            response.headers["Cache-Control"] = "public, max-age=31536000, immutable"
        if name == "index.html":
            response.headers["Content-Security-Policy"] = CSP
        return response
