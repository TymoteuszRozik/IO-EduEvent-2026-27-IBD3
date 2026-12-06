"""Punkt wejścia aplikacji EduEvent (FastAPI).

Uruchomienie:  uvicorn app.main:app --reload
Dokumentacja:  http://localhost:8000/docs
"""
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import get_settings
from app.core.database import Base, get_engine, get_session_factory
from app.users import models as _users_models  # noqa: F401  (rejestruje tabele w Base.metadata)
from app.users.routers import auth_router, role_router, user_router
from app.users.seed import seed_admin, seed_roles


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Na potrzeby projektu tworzymy tabele przy starcie.
    Base.metadata.create_all(bind=get_engine())
    with get_session_factory()() as db:
        seed_roles(db)
        seed_admin(db, get_settings())
    yield


def create_app() -> FastAPI:
    app = FastAPI(title="EduEvent API", version="0.1.0", lifespan=lifespan)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=get_settings().cors_origins,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Moduł 1: użytkownicy i autoryzacja
    app.include_router(auth_router)
    app.include_router(user_router)
    app.include_router(role_router)

    # Tu pozostałe moduły dopisują swoje routery, np.:
    # app.include_router(events_router)         # moduł 2
    # app.include_router(registrations_router)  # moduł 3
    # app.include_router(calendar_router)       # moduł 4
    # app.include_router(attendance_router)     # moduł 5
    # app.include_router(admin_router)          # moduł 6

    @app.get("/health", tags=["System"])
    def health():
        return {"status": "ok"}

    return app


app = create_app()
