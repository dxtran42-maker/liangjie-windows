"""FastAPI application factory."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import sessionmaker

from . import __version__
from .config import Settings, get_settings
from .content_import import import_content
from .db import make_engine, run_migrations
from .backup import backup_if_due
from .routers import ai, auth, chat, backups, cards, curriculum, examples, health, practice, reference, sessions, tests, tts, users
from .secrets import make_store
from .security import load_or_create_secret


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    database_url = settings.resolved_database_url()

    run_migrations(database_url)
    engine = make_engine(database_url)
    session_factory = sessionmaker(bind=engine, expire_on_commit=False)
    if settings.import_content:
        with session_factory() as session:
            import_content(session)

    app = FastAPI(title="LiangJie server", version=__version__)
    app.state.settings = settings
    app.state.engine = engine
    app.state.session_factory = session_factory
    app.state.secret = load_or_create_secret(settings.resolved_data_dir())
    app.state.secrets = make_store(settings.secret_store, settings.resolved_data_dir())
    if settings.auto_backup:
        backup_if_due(engine, settings.resolved_data_dir())

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    for router in (health.router, auth.router, users.router, curriculum.router, cards.router, reference.router, tts.router, sessions.router, practice.router, tests.router, backups.router, ai.router, examples.router, chat.router):
        app.include_router(router, prefix="/v1")
    return app
