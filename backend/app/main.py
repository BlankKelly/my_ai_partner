from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from app.core.config import settings
from app.core.logging import logger
from app.api import skills, chat, chat_simple, history
from app.database import init_db


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    logger.info("Database initialized")
    yield


app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(skills.router, prefix=settings.API_PREFIX)
app.include_router(chat.router, prefix=settings.API_PREFIX)
app.include_router(chat_simple.router, prefix=settings.API_PREFIX)
app.include_router(history.router, prefix=settings.API_PREFIX)

# 应用启动时记录日志
logger.info(f"Starting {settings.PROJECT_NAME} v{settings.VERSION}")
logger.info(f"API prefix: {settings.API_PREFIX}")


@app.get("/")
async def root():
    logger.info("Root endpoint accessed")
    return {"message": "My AI Brother API", "version": settings.VERSION}


@app.get("/health")
async def health():
    logger.info("Health check endpoint accessed")
    return {"status": "healthy"}
