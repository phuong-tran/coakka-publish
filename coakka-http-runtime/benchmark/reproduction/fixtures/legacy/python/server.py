"""Fixed-response CoAkka, FastAPI, and Starlette benchmark applications."""

from __future__ import annotations

import hashlib
from pathlib import Path
import uvicorn

BODY = b"0123456789abcdef0123456789abcdef"
CONTENT_TYPE = "application/octet-stream"


def identify(kind, filename):
    file = Path(filename).resolve(strict=True)
    digest = hashlib.sha256(file.read_bytes()).hexdigest()
    print(f"identity-{kind}={file}\t{digest}", flush=True)


def __getattr__(name: str) -> object:
    """Build only Uvicorn's selected app; exclude unrelated server imports/RSS."""
    if name == "fastapi_app":
        import fastapi
        from fastapi import FastAPI
        from fastapi.responses import Response as FrameworkResponse

        identify("fixture", __file__)
        identify("module", fastapi.__file__)
        identify("module", uvicorn.__file__)
        app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)

        @app.get("/fixed", response_model=None)
        async def fixed() -> object:
            """Send immutable bytes without JSON serialization."""
            return FrameworkResponse(BODY, media_type=CONTENT_TYPE)

        return app
    if name == "starlette_app":
        import starlette
        from starlette.applications import Starlette
        from starlette.responses import Response as FrameworkResponse
        from starlette.routing import Route

        identify("fixture", __file__)
        identify("module", starlette.__file__)
        identify("module", uvicorn.__file__)
        async def fixed(_request: object) -> object:
            """Send the identical body through real Starlette routing."""
            return FrameworkResponse(BODY, media_type=CONTENT_TYPE)

        return Starlette(routes=[Route("/fixed", fixed)])
    raise AttributeError(name)
