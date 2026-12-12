"""Small notes API used to demonstrate a hardened Kubernetes deployment."""
from __future__ import annotations

import logging
import os
import time
from uuid import uuid4

from fastapi import FastAPI, HTTPException, Request, Response
from pydantic import BaseModel, Field

logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"), format='{"ts":"%(asctime)s","level":"%(levelname)s","msg":"%(message)s"}')
log = logging.getLogger("notes-api")

app = FastAPI(title="notes-api", version=os.getenv("APP_VERSION", "dev"), docs_url=None, redoc_url=None)
_notes: dict[str, dict] = {}
_started = time.time()


class NoteIn(BaseModel):
    title: str = Field(min_length=1, max_length=120)
    body: str = Field(default="", max_length=5000)


SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "no-referrer",
    "Content-Security-Policy": "default-src 'none'; frame-ancestors 'none'",
    "Cache-Control": "no-store",
}


@app.middleware("http")
async def security_headers(request: Request, call_next):
    response: Response = await call_next(request)
    response.headers.update(SECURITY_HEADERS)
    if "server" in response.headers:
        del response.headers["server"]
    log.info("%s %s %s", request.method, request.url.path, response.status_code)
    return response


@app.get("/healthz")
def healthz():
    return {"status": "ok"}


@app.get("/readyz")
def readyz():
    return {"status": "ready", "uptime_s": round(time.time() - _started, 1)}


@app.get("/api/notes")
def list_notes():
    return list(_notes.values())


@app.post("/api/notes", status_code=201)
def create_note(note: NoteIn):
    item = {"id": str(uuid4()), **note.model_dump()}
    _notes[item["id"]] = item
    return item


@app.get("/api/notes/{note_id}")
def get_note(note_id: str):
    if note_id not in _notes:
        raise HTTPException(404, "note not found")
    return _notes[note_id]


@app.delete("/api/notes/{note_id}", status_code=204)
def delete_note(note_id: str):
    if _notes.pop(note_id, None) is None:
        raise HTTPException(404, "note not found")
