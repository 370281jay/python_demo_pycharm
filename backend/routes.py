"""API routes for the TinyFrame backend."""

from typing import List

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from . import schemas, services
from .db import SessionLocal

router = APIRouter(prefix="/frames", tags=["frames"])


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def _to_schema(record) -> schemas.TFFrameOut:
    return schemas.TFFrameOut(
        id=record.id,
        raw_hex=record.raw_hex,
        presence=record.presence,
        respiration_bpm=record.respiration_bpm,
        heart_rate_bpm=record.heart_rate_bpm,
        distance_min_cm=record.distance_min_cm,
        distance_max_cm=record.distance_max_cm,
        motion_level=record.motion_level,
        amplitude=record.amplitude,
        reserved=record.reserved,
        source=record.source,
        created_at=record.created_at,
    )


@router.post("/", response_model=schemas.TFFrameOut)
def ingest_frame(payload: schemas.TFFrameIn, db: Session = Depends(get_db)):
    record = services.parse_and_store_raw_frame(db, payload.raw_hex)
    return _to_schema(record)


@router.get("/latest", response_model=list[schemas.TFFrameOut])
def list_latest_frames(
    limit: int = Query(20, ge=1, le=200, description="返回最新记录数量"),
    db: Session = Depends(get_db),
):
    records = services.fetch_recent_frames(db, limit=limit)
    return [_to_schema(r) for r in records]


__all__ = ["router"]
