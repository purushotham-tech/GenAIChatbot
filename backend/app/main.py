from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api.routes import auth

from app.api.routes import health, chat
from app.db.mongodb import (
    connect_to_mongodb,
    close_mongodb_connection
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    await connect_to_mongodb()

    yield

    await close_mongodb_connection()


app = FastAPI(
    title="GenAI AI Chatbot",
    description="Backend API for our AI Chatbot",
    version="1.0.0",
    lifespan=lifespan
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


app.include_router(health.router, tags=["Health"])
app.include_router(chat.router, prefix="/api/v1", tags=["Chat"])

app.include_router(
    auth.router,
    prefix="/api/v1/auth",
    tags=["Authentication"]
)


@app.get("/")
async def root():
    return {"message": "Welcome to GenAI AI Chatbot API"}