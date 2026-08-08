import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.api import auth, chat, orders, tickets, returns, admin, knowledge

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("SupportFlow AI backend starting...")
    logger.info(f"LLM Provider: {settings.LLM_PROVIDER} | Model: {settings.LLM_MODEL}")
    logger.info(f"Environment: {settings.ENVIRONMENT}")
    yield
    logger.info("SupportFlow AI backend shutting down...")


app = FastAPI(
    title="SupportFlow AI",
    description="AI-powered customer support for modern commerce",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/api/docs",
    redoc_url="/api/redoc",
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.FRONTEND_URL, "http://localhost:5173", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Routers
app.include_router(auth.router)
app.include_router(chat.router)
app.include_router(orders.router)
app.include_router(tickets.router)
app.include_router(returns.router)
app.include_router(admin.router)
app.include_router(knowledge.router)


@app.get("/api/health")
async def health_check():
    return {
        "status": "ok",
        "service": "SupportFlow AI",
        "version": "1.0.0",
    }
