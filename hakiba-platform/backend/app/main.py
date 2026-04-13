from contextlib import asynccontextmanager
from pathlib import Path
import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.config import settings
from app.database import engine, Base, AsyncSessionLocal
from app.routers import brand, product, webhook
from app.routers import caption, orchestrate, graphics

# Import all models so Base knows about them for create_all
import app.models  # noqa: F401

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # 1. Ensure tables exist
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    logger.info("Database tables ensured.")

    # 2. Ensure storage directories exist
    Path(settings.GRAPHIC_STORAGE_PATH).mkdir(parents=True, exist_ok=True)
    Path(settings.UPLOAD_PATH).mkdir(parents=True, exist_ok=True)

    # 3. Register agents
    from app.agents.caption_agent import CaptionAgent
    from app.agents.calendar_agent import CalendarAgent
    from app.agents.website_copy_agent import WebsiteCopyAgent
    from app.agents.graphic_prompt_agent import GraphicPromptAgent
    from app.agents.orchestrator_agent import OrchestratorAgent
    from app.registry import AgentRegistry

    AgentRegistry.register("caption",        CaptionAgent)
    AgentRegistry.register("calendar",       CalendarAgent)
    AgentRegistry.register("website",        WebsiteCopyAgent)
    AgentRegistry.register("graphic_prompt", GraphicPromptAgent)
    AgentRegistry.register("orchestrator",   OrchestratorAgent)
    logger.info("Registered agents: %s", ", ".join(AgentRegistry._agents.keys()))

    # 4. Seed initial data if empty
    from app.seed import seed_initial_data
    async with AsyncSessionLocal() as session:
        await seed_initial_data(session)

    yield

    await engine.dispose()
    logger.info("Database connection pool disposed.")


app = FastAPI(
    title="Hakiba AI Marketing Platform",
    description="Agent-orchestra system for Hakiba — Indonesian bag brand",
    version="0.4.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(brand.router)
app.include_router(product.router)
app.include_router(caption.router)
app.include_router(orchestrate.router)
app.include_router(graphics.router)
app.include_router(webhook.router)

# Serve uploaded images as static files
uploads = Path(settings.UPLOAD_PATH)
uploads.mkdir(parents=True, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=str(uploads)), name="uploads")


@app.get("/health")
async def health():
    return {"status": "ok", "service": "hakiba-backend", "version": "0.4.0"}
