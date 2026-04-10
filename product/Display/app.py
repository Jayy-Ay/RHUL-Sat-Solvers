"""Application entry point for the SAT solver visualiser."""

from __future__ import annotations
from pathlib import Path
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from .api import router as api_router


BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"

"""Serve frontend assets without browser caching during local development."""
class NoCacheStaticFiles(StaticFiles):
    async def get_response(self, path, scope):
        response = await super().get_response(path, scope)
        if getattr(response, "status_code", None) == 200:
            response.headers["Cache-Control"] = "no-store"
        return response

# The rest of the code in this file is just standard FastAPI setup
app = FastAPI(
    title="SAT Solver Visualiser",
    summary="Interactive SAT solver teaching and comparison platform",
)
app.include_router(api_router, prefix="/api")
app.mount("/static", NoCacheStaticFiles(directory=STATIC_DIR), name="static")


@app.get("/")
def index():
    return FileResponse(STATIC_DIR / "index.html", headers={"Cache-Control": "no-store"})


@app.get("/{path_name:path}")
def spa_fallback(path_name):
    if path_name.startswith("api/"):
        raise HTTPException(status_code=404, detail="Not found")
    return FileResponse(STATIC_DIR / "index.html", headers={"Cache-Control": "no-store"})
