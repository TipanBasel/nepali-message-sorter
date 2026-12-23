"""The web page and its API.

    uvicorn sorter.main:app        then open http://127.0.0.1:8010

There is no login, so it is made for one person on their own computer.
"""

from pathlib import Path
from threading import Lock
from typing import Literal
from urllib.parse import urlsplit

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from starlette.middleware.trustedhost import TrustedHostMiddleware

from sorter.data import DATA, GROUPS, save_message
from sorter.model import Sorter
from sorter.text import simplify

STATIC = Path(__file__).parent / "static"


class Message(BaseModel):
    message: str = Field(min_length=1, max_length=500, pattern=r"\S")


class Feedback(Message):
    group: Literal[tuple(GROUPS)]


def create_app(collected: Path) -> FastAPI:
    app = FastAPI(title="Nepali Message Sorter")
    sorter = Sorter()  # training takes less than a second, so no model file is needed
    lock = Lock()

    @app.middleware("http")
    async def only_our_own_page(request: Request, call_next):
        """Other websites open in the same browser must not be able to add messages here."""
        origin = request.headers.get("origin")
        if origin and urlsplit(origin).netloc != request.headers.get("host"):
            return JSONResponse({"detail": "Requests from other sites are not allowed."}, 403)
        return await call_next(request)

    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost"])

    @app.post("/api/sort")
    def sort(body: Message) -> dict:
        """Nothing is saved here."""
        answer = sorter.sort(body.message)
        return {"group": answer.group, "sure": answer.sure, "others": answer.others[:3],
                "words": answer.words, "simplified": simplify(body.message)}

    @app.post("/api/feedback", status_code=204)
    def feedback(body: Feedback) -> None:
        """Save a message with the group that a person chose, for training or testing later."""
        with lock:
            save_message(collected, body.message, body.group)

    app.mount("/", StaticFiles(directory=STATIC, html=True), name="static")
    return app


app = create_app(DATA / "collected.txt")
