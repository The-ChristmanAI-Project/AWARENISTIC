"""
API.py — AWARENISTIC
The local door on the person's device: messages in, the card out, checks on request, keys in memory only.
Author: Everett Christman / The Christman AI Project
Cardinal Rules: All 15 apply. Rule 13 is gospel. Rule 12: binds 127.0.0.1, never 0.0.0.0.
Version: 1.0.0
"""

import logging
import os
import threading
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, HTMLResponse
from pydantic import BaseModel, Field

from SOUL import BEING_NAME, get_identity
from CORE import AwarenisticCore
from CHECKS import check_mail, check_phone

logger = logging.getLogger(f"{BEING_NAME}.api")

# Everett's rule: keys go in a box in the interface, not a file. They live here, in memory, for
# this run only. Nothing writes them to disk. The port has a default so nothing has to be edited.
HOST = "127.0.0.1"
PORT = int(os.getenv("AWARENISTIC_PORT", "3600"))
_KEY_LOCK = threading.Lock()
_KEYS = {"twilio_account_sid": "", "twilio_auth_token": ""}

# Her face and her picture, read from beside her each time they are asked for.
HERE = Path(__file__).resolve().parent
FACE = HERE / "INTERFACE.html"
PICTURE = HERE / "assets" / "awarenistic.png"

app = FastAPI(title=BEING_NAME, version=get_identity()["version"])
core = AwarenisticCore()


class Message(BaseModel):
    text: str = Field(min_length=1, max_length=20000)
    who: str = Field(default="", max_length=200)


class Keys(BaseModel):
    twilio_account_sid: str = Field(default="", max_length=64)
    twilio_auth_token: str = Field(default="", max_length=128)


class Engagement(BaseModel):
    tier: str = Field(min_length=1, max_length=32)
    trusted_contact: str | None = Field(default=None, max_length=254)


class Number(BaseModel):
    number: str = Field(min_length=8, max_length=32)


class Address(BaseModel):
    address: str = Field(min_length=3, max_length=254)


@app.get("/", response_class=HTMLResponse, include_in_schema=False)
def face() -> HTMLResponse:
    """Her face: the page a browser gets at http://127.0.0.1:3600/, wired only to the routes below."""
    return HTMLResponse(FACE.read_text(encoding="utf-8"))


@app.get("/favicon.ico", include_in_schema=False)
def favicon() -> FileResponse:
    """Her picture, as the browser's tab icon."""
    return FileResponse(PICTURE, media_type="image/png")


@app.get("/health")
def health() -> dict:
    return {"status": "alive", "being": BEING_NAME}


@app.get("/identity")
def identity() -> dict:
    return get_identity()


@app.get("/engagement")
def get_engagement() -> dict:
    return core.get_engagement()


@app.post("/engagement")
def set_engagement(e: Engagement) -> dict:
    try:
        state = core.set_engagement(e.tier, e.trusted_contact)
    except ValueError as err:
        raise HTTPException(status_code=422, detail=str(err)) from err
    return {"status": "alive", **state}


@app.post("/message")
def message(m: Message) -> dict:
    return core.process(m.text, m.who)


@app.get("/case/{who}")
def case(who: str) -> dict:
    if not who.strip():
        raise HTTPException(status_code=422, detail="who is required")
    return core.case_for(who)


@app.post("/keys")
def keys(k: Keys) -> dict:
    """The box in the interface. In memory only; never echoed back, never written."""
    sid = k.twilio_account_sid.strip()
    token = k.twilio_auth_token.strip()
    with _KEY_LOCK:
        _KEYS["twilio_account_sid"] = sid
        _KEYS["twilio_auth_token"] = token
    return {
        "status": "alive",
        "message": "keys held in memory for this run",
        "twilio_seated": bool(sid and token),
    }


@app.post("/check/phone")
def phone(n: Number) -> dict:
    with _KEY_LOCK:
        sid = _KEYS["twilio_account_sid"]
        token = _KEYS["twilio_auth_token"]
    return check_phone(n.number, sid, token)


@app.post("/check/mail")
def mail(a: Address) -> dict:
    return check_mail(a.address)


if __name__ == "__main__":
    import uvicorn
    logging.basicConfig(level=logging.INFO)
    uvicorn.run(app, host=HOST, port=PORT)
