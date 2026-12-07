"""FastAPI application factory."""

import threading
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import sessionmaker

from . import __version__
from .config import Settings, get_settings
from .content_import import import_content
from .db import make_engine, run_migrations
from .backup import backup_if_due
from . import sync, sync_client  # noqa: F401 - registers the change tracking
from .routers import sync as sync_router
from .routers import ai, auth, chat, backups, cards, curriculum, examples, health, practice, reference, sessions, tests, tts, users
from .secrets import EnvStore, make_store
from .security import LoginGuard, load_or_create_secret
from .ai import KEY_NAME


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    if settings.cloud and len(settings.jwt_secret) < 32:
        raise RuntimeError("Cloud mode needs LIANGJIE_JWT_SECRET, at least 32 characters, in the host's secret settings.")
    database_url = settings.resolved_database_url()

    run_migrations(database_url)
    engine = make_engine(database_url)
    session_factory = sessionmaker(bind=engine, expire_on_commit=False)
    if settings.import_content:
        with session_factory() as session:
            import_content(session)

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        stop = threading.Event()
        if not settings.cloud and settings.background_sync:
            threading.Thread(target=sync_client.run_background, args=(app, stop), name="cloud-sync", daemon=True).start()
        yield
        stop.set()

    app = FastAPI(title="LiangJie server", version=__version__, lifespan=lifespan)
    app.state.settings = settings
    app.state.engine = engine
    app.state.session_factory = session_factory
    if settings.cloud:
        app.state.secret = settings.jwt_secret
        app.state.secrets = EnvStore({KEY_NAME: settings.gemini_api_key})
    else:
        app.state.secret = load_or_create_secret(settings.resolved_data_dir())
        app.state.secrets = make_store(settings.secret_store, settings.resolved_data_dir())
    app.state.login_guard = LoginGuard(settings.login_attempts, settings.login_lock_minutes)
    if settings.auto_backup and not settings.cloud:
        backup_if_due(engine, settings.resolved_data_dir())

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    if settings.cloud:

        @app.middleware("http")
        async def security_headers(request, call_next):  # type: ignore[no-untyped-def]
            response = await call_next(request)
            response.headers.setdefault("Strict-Transport-Security", "max-age=31536000")
            response.headers.setdefault("X-Content-Type-Options", "nosniff")
            response.headers.setdefault("X-Frame-Options", "DENY")
            response.headers.setdefault("Referrer-Policy", "same-origin")
            return response

    for router in (health.router, auth.router, users.router, curriculum.router, cards.router, reference.router, tts.router, sessions.router, practice.router, tests.router, backups.router, ai.router, examples.router, chat.router, sync_router.router):
        app.include_router(router, prefix="/v1")
    return app
