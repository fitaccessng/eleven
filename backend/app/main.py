from contextlib import asynccontextmanager
import asyncio

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pathlib import Path

from app.api.routes.organisations import router as organisations_router
from app.api.routes.players import router as players_router
from app.api.routes.system import router as system_router
from app.api.routes.player_engine import router as player_engine_router
from app.api.routes.auth import router as auth_router
from app.api.routes.dashboard import router as dashboard_router
from app.api.routes.location import router as location_router
from app.api.routes.matches import router as matches_router
from app.api.routes.scouting import router as scouting_router
from app.api.routes.squad import router as squad_router
from app.api.routes.leagues import router as leagues_router
from app.db.session import SessionLocal
from app.services.player_population_service import PlayerPopulationService
from app.services.match_service import match_scheduler
from app.core.config import settings
from app.db.session import engine
from app.models import Base


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    async with SessionLocal() as db:
        await PlayerPopulationService(db).ensure_population(1000)
    scheduler = asyncio.create_task(match_scheduler(SessionLocal))
    try:
        yield
    finally:
        scheduler.cancel()
        try:
            await scheduler
        except asyncio.CancelledError:
            pass


app = FastAPI(title=settings.app_name, lifespan=lifespan)
static_dir = Path(__file__).resolve().parents[2] / 'static'
static_dir.mkdir(parents=True, exist_ok=True)
app.mount('/images', StaticFiles(directory=static_dir), name='images')
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins.split(','),
    allow_credentials=True,
    allow_methods=['*'],
    allow_headers=['*'],
)

app.include_router(system_router, prefix='/api')
app.include_router(organisations_router, prefix='/api')
app.include_router(players_router, prefix='/api')
app.include_router(player_engine_router, prefix='/api')
app.include_router(auth_router, prefix='/api')
app.include_router(dashboard_router, prefix='/api')
app.include_router(location_router, prefix='/api')
app.include_router(matches_router, prefix='/api')
app.include_router(scouting_router, prefix='/api')
app.include_router(squad_router, prefix='/api')
app.include_router(leagues_router, prefix='/api')
