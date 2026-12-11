"""FastAPI application entrypoint."""
from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from .config import settings
from .db import Base, SessionLocal, engine
from .routers import coach, imports, interviews, knowledge, review, system, workflows
from .services import indexing

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("app")


def init_db(seed: bool = True):
    from . import models  # noqa: F401  (register tables)
    from .migrations import run_migrations

    Base.metadata.create_all(engine)
    run_migrations(engine)
    indexing.ensure_fts()
    if seed:
        from sqlalchemy import text

        from .seed.demo import seed_demo
        from .seed.reference import seed_reference

        db = SessionLocal()
        try:
            seed_reference(db)  # idempotent general library
            # Demo data is seeded once; after the user deletes it, it only comes back via "Reset demo data".
            done = db.execute(text("SELECT 1 FROM schema_migrations WHERE id='demo_seeded'")).first()
            has_demo = db.execute(text("SELECT 1 FROM interviews WHERE data_origin='demo' LIMIT 1")).first()
            if not done and has_demo:
                db.execute(text("INSERT INTO schema_migrations(id) VALUES ('demo_seeded')"))
                db.commit()
            elif not done:
                log.info("Seeding demo data…")
                seed_demo(db)
                db.execute(text("INSERT INTO schema_migrations(id) VALUES ('demo_seeded')"))
                db.commit()
        finally:
            db.close()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db(seed=True)
    yield


app = FastAPI(title="Career Intelligence System API", version="1.0.0", lifespan=lifespan,
              description="Local-first personal career knowledge, interview intelligence and practice platform.")
app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origins, allow_credentials=True, allow_methods=["*"], allow_headers=["*"])


@app.exception_handler(Exception)
async def unhandled(request: Request, exc: Exception):
    log.exception("Unhandled error on %s", request.url.path)
    return JSONResponse(status_code=500, content={"detail": f"{type(exc).__name__}: {exc}"})


for r in (system.router, knowledge.router, interviews.router, imports.router, workflows.router, review.router, coach.router):
    app.include_router(r, prefix="/api")

