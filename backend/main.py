"""FastAPI application entrypoint for Paytm Merchant Mix Experiment Engine."""

from __future__ import annotations

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.api.routes import router
from backend.config import get_settings
from backend.data.database import DatabaseManager
from backend.data.generator import seed_database
from backend.experiments.manager import seed_initial_experiment


@asynccontextmanager
async def lifespan(_: FastAPI):
    settings = get_settings()
    db = DatabaseManager()
    if not db.has_data():
        seed_database(db, seed=settings.default_random_seed)
        seed_initial_experiment(db)
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="Paytm Merchant Mix Experiment Engine",
        description=(
            "AI-powered merchant payment intelligence, simulation, and controlled "
            "experimentation platform built by Team bonz.ai using SYNTHETIC data."
        ),
        version="1.0.0",
        lifespan=lifespan,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(router)
    return app


app = create_app()
