import logging
from pathlib import Path
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse
from app.database import engine, Base
from app.routers import auth, chat, websocket
from app.middleware import LoggingMiddleware

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
)

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Чат-бот поддержки MesceridShop",
    description="API чат-бота поддержки магазина электроники",
    version="1.0.0",
)

app.add_middleware(LoggingMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

BASE_DIR = Path(__file__).resolve().parent.parent
app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")


@app.get("/", response_class=HTMLResponse)
def root():
    return (BASE_DIR / "static" / "index.html").read_text(encoding="utf-8")


app.include_router(auth.router)
app.include_router(chat.router)
app.include_router(websocket.router)