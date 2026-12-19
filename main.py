import asyncio

try:
    asyncio.get_event_loop()
except RuntimeError:
    asyncio.set_event_loop(asyncio.new_event_loop())
import os
import sqlite3
from typing import Optional

import uvicorn
from fastapi import FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import asyncio

try:
    asyncio.get_event_loop()
except RuntimeError:
    asyncio.set_event_loop(asyncio.new_event_loop())
from pyrogram import Client

API_ID = int(os.environ["29981494"])
API_HASH = os.environ["6885ab29b9adc8226590d14c052bc90d"]
SESSION_STRING = os.environ["BQHJezYAkcnAarJc4ryzkIxQzy3TAgYdcRoIQZqotoeR9ort0BaQQE2DoOLRMUaHvolUQ018NBDAeWIz-1Ty0TqCIy-B-5gaI67lqgQmd7xbpnwShkQ8HXsNpci3R_EMH0otjiA41uj7dA6HtWqPfYFiYJZWvbvoA-Kz--g0qRIUSFpIULmsLjbwWOezgrqEhUfnAj4y7KVDdalr9ldONzxVi6V4VFIcOxYz6Cefb0XFxjgva11bii7HRvXCe2O69Kgy20wQhbK7kmn_vjskRlMmuYBVKNTioxUknLjjHDlZzj16ErFTNSMYmlEHBcR1S2Q-TCt-z92p5UEKbswb-R3NBSaAeAAAAAIgRUtHAQ"]
CHANNEL_ID = int(os.environ["-1006018190393"])
ADMIN_KEY = os.environ.get("hacko_tech_movie_597", "")
DB_PATH = os.environ.get("DB_PATH", "movies.db")

app = FastAPI(title="Telegram Movie API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

bot = Client(
    name="movie_streamer",
    api_id=API_ID,
    api_hash=API_HASH,
    session_string=SESSION_STRING,
    in_memory=True,
)


class MovieIn(BaseModel):
    title: str
    message_id: int
    embed_url: Optional[str] = ""


def init_db() -> None:
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS movies (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                message_id INTEGER NOT NULL,
                embed_url TEXT DEFAULT ''
            )
            """
        )


@app.on_event("startup")
async def on_startup() -> None:
    init_db()
    await bot.start()


@app.on_event("shutdown")
async def on_shutdown() -> None:
    if bot.is_connected:
        await bot.stop()


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.get("/movies")
def list_movies() -> list[dict]:
    with sqlite3.connect(DB_PATH) as conn:
        rows = conn.execute(
            "SELECT id, title, message_id, embed_url FROM movies ORDER BY id DESC"
        ).fetchall()
    return [
        {
            "id": r[0],
            "title": r[1],
            "message_id": r[2],
            "embed_url": r[3],
        }
        for r in rows
    ]


@app.post("/admin/movies")
async def add_movie(
    movie: MovieIn,
    x_admin_key: str = Header(default=""),
) -> dict:
    if not ADMIN_KEY or x_admin_key != ADMIN_KEY:
        raise HTTPException(status_code=401, detail="Invalid admin key")

    msg = await bot.get_messages(CHANNEL_ID, movie.message_id)
    if not msg or msg.empty:
        raise HTTPException(status_code=404, detail="Message not found in channel")

    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.execute(
            "INSERT INTO movies (title, message_id, embed_url) VALUES (?, ?, ?)",
            (movie.title, movie.message_id, movie.embed_url or ""),
        )
        movie_id = cur.lastrowid

    return {"id": movie_id, "status": "added"}


if __name__ == "__main__":
    port = int(os.environ.get("SERVER_PORT", os.environ.get("PORT", 8000)))
    uvicorn.run("main:app", host="0.0.0.0", port=port)