import os
from collections.abc import Callable
from contextlib import asynccontextmanager
from datetime import datetime, timezone

from fastapi import FastAPI
from sqlalchemy.orm import sessionmaker

from app import __version__
from app.database import Base, build_engine
from app.routers import auth, posts
from app.schemas import HealthResponse
from app.security import MIN_SECRET_LENGTH

DEFAULT_DATABASE_URL = "sqlite:///./piazza.db"


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def create_app(
    database_url: str | None = None,
    jwt_secret: str | None = None,
    clock: Callable[[], datetime] | None = None,
) -> FastAPI:
    """Build the API. Tests pass their own database, secret and clock."""
    secret = jwt_secret or os.getenv("JWT_SECRET", "")
    if len(secret) < MIN_SECRET_LENGTH:
        raise RuntimeError(f"JWT_SECRET must contain at least {MIN_SECRET_LENGTH} characters")
    engine = build_engine(database_url or os.getenv("DATABASE_URL", DEFAULT_DATABASE_URL))

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        Base.metadata.create_all(engine)
        yield
        engine.dispose()

    app = FastAPI(
        title="Piazza API",
        version=__version__,
        description="Publish posts by topic, react and comment until they expire.",
        lifespan=lifespan,
    )
    app.state.sessions = sessionmaker(bind=engine, expire_on_commit=False)
    app.state.jwt_secret = secret
    app.state.clock = clock or utc_now

    app.include_router(auth.router)
    app.include_router(posts.router)

    @app.get("/health", response_model=HealthResponse, tags=["health"])
    def health():
        return HealthResponse(status="ok", version=__version__)

    return app
