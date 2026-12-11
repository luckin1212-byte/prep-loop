"""Shared helpers: JSON (de)serialization of list columns and a generic CRUD router factory."""
from __future__ import annotations

from typing import Callable

from fastapi import APIRouter, Body, Depends, HTTPException, Query, Request
from sqlalchemy import or_
from sqlalchemy.orm import Session

from ..db import dumps, get_db, loads

JSON_FIELDS = {"competencies", "job_functions", "tags", "keywords", "source_file_ids", "related_metrics", "steps", "potential_questions",
               "payload", "provenance", "meta", "scores", "evaluation", "extracted", "content", "config", "turns", "segments",
               "evidence", "feedback", "result"}


def ser(obj, exclude: set[str] | None = None) -> dict:
    d = obj.to_dict(exclude)
    for k in list(d):
        if k in JSON_FIELDS and isinstance(d[k], str):
            d[k] = loads(d[k], d[k])
    return d


def apply(obj, data: dict, readonly: set[str] = frozenset({"id", "created_at", "updated_at"})):
    cols = {c.name for c in obj.__table__.columns}
    for k, v in data.items():
        if k in cols and k not in readonly:
            if k in JSON_FIELDS and not isinstance(v, str) and v is not None:
                v = dumps(v)
            setattr(obj, k, v)


def origin_filter(q, model, origin: str | None):
    return q.filter(model.data_origin == origin) if origin in ("demo", "real") else q


def crud_router(model, prefix: str, *, search_fields: tuple[str, ...] = (), filters: tuple[str, ...] = (),
                on_change: Callable | None = None, on_delete: Callable | None = None, order_by: str = "created_at",
                extra_detail: Callable | None = None) -> APIRouter:
    r = APIRouter(prefix=prefix)

    @r.get("")
    def list_items(request: Request, origin: str | None = None, q: str | None = None, limit: int = Query(500, le=2000),
                   db: Session = Depends(get_db)):
        """List with optional ?origin=demo|real, ?q= text search and equality filters on whitelisted columns."""
        query = origin_filter(db.query(model), model, origin)
        if q and search_fields:
            query = query.filter(or_(*[getattr(model, f).ilike(f"%{q}%") for f in search_fields]))
        for f in filters:
            v = request.query_params.get(f)
            if v:
                query = query.filter(getattr(model, f) == v)
        return [ser(x) for x in query.order_by(getattr(model, order_by).desc()).limit(limit).all()]

    @r.get("/{item_id}")
    def get_item(item_id: str, db: Session = Depends(get_db)):
        obj = db.get(model, item_id)
        if not obj:
            raise HTTPException(404, "Not found")
        d = ser(obj)
        if extra_detail:
            d.update(extra_detail(db, obj))
        return d

    @r.post("")
    def create_item(data: dict = Body(...), db: Session = Depends(get_db)):
        obj = model()
        data.setdefault("data_origin", "real")
        apply(obj, data)
        db.add(obj)
        db.flush()
        if on_change:
            on_change(db, obj)
        db.commit()
        return ser(obj)

    @r.patch("/{item_id}")
    def update_item(item_id: str, data: dict = Body(...), db: Session = Depends(get_db)):
        obj = db.get(model, item_id)
        if not obj:
            raise HTTPException(404, "Not found")
        apply(obj, data, readonly={"id", "created_at", "updated_at", "data_origin"})
        db.flush()
        if on_change:
            on_change(db, obj)
        db.commit()
        return ser(obj)

    @r.delete("/{item_id}")
    def delete_item(item_id: str, db: Session = Depends(get_db)):
        obj = db.get(model, item_id)
        if not obj:
            raise HTTPException(404, "Not found")
        if on_delete:
            on_delete(db, obj)
        db.delete(obj)
        db.commit()
        return {"deleted": item_id}

    return r
