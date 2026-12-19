import os
import sqlite3
from fastapi import FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from pyrogram import Client

API_ID = int(os.environ["API_ID"])
API_HASH = os.environ["API_HASH"]
CHANNEL_ID = int(os.environ["CHANNEL_ID"])
SESSION_STRING = os.environ["SESSION_STRING"]
ADMIN_KEY = os.environ["ADMIN_KEY"]
DB_PATH = os.environ.get("DB_PATH", "movies.db")

app = FastAPI(title="Telegram Movie Mini App Backend")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

bot = Client(
    "movie_bot",
    api_id=API_ID,
    api_hash=API_HASH,
    session_string=SESSION_STRING,
    in_memory=True,
)


def init_db():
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
async def startup():
    init_db()
    await bot.start()


@app.on_event("shutdown")
async def shutdown():
    await bot.stop()


class MovieIn(BaseModel):
    title: str
    message_id: int
    embed_url: str = ""


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/movies")
def list_movies():
    with sqlite3.connect(DB_PATH) as conn:
        rows = conn.execute(
            "SELECT id, title, message_id, embed_url FROM movies ORDER BY id DESC"
        ).fetchall()
    return [
        {"id": r[0], "title": r[1], "message_id": r[2], "embed_url": r[3]}
        for r in rows
    ]


@app.post("/admin/movies")
async def add_movie(movie: MovieIn, x_admin_key: str = Header(default="")):
    if x_admin_key != ADMIN_KEY:
        raise HTTPException(status_code=401, detail="Invalid admin key")
    msg = await bot.get_messages(CHANNEL_ID, movie.message_id)
    if not msg or msg.empty:
        raise HTTPException(status_code=404, detail="Message not found in channel")
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.execute(
            "INSERT INTO movies (title, message_id, embed_url) VALUES (?, ?, ?)",
            (movie.title, movie.message_id, movie.embed_url),
        )
        movie_id = cur.lastrowid
    return {"id": movie_id, "status": "added"}