"""Business logic for working with TinyFrame data."""

from typing import List

from sqlalchemy.orm import Session
from fastapi import HTTPException

from . import models, schemas

VITAL_FRAME_LEN = 15  # 生命体征固定帧长度（字节）


def _parse_vitals_frame(bin_frame: bytes) -> dict:
    if len(bin_frame) != VITAL_FRAME_LEN:
        raise ValueError("长度错误")
    if bin_frame[0:2] != b"\xAA\x55":
        raise ValueError("帧头错误")
    if bin_frame[-2:] != b"\x0D\x0A":
        raise ValueError("帧尾错误")

    presence = bin_frame[2]
    resp = bin_frame[3]
    heart = bin_frame[4]
    dist_code = bin_frame[5]
    motion = bin_frame[6]
    amp = (bin_frame[7] << 8) | bin_frame[8]
    reserved_hex = bin_frame[9:13].hex().upper()

    min_cm = dist_code * 15
    max_cm = min_cm + 15

    return {
        "presence": presence,
        "respiration_bpm": resp,
        "heart_rate_bpm": heart,
        "distance_min_cm": min_cm,
        "distance_max_cm": max_cm,
        "motion_level": motion,
        "amplitude": amp,
        "reserved": reserved_hex,
    }


def parse_and_store_raw_frame(db: Session, raw_hex: str, source: str = "raw_api") -> models.TFFrame:
    # 允许末尾额外带 0D0A（ASCII 十六进制多写），裁剪后再解码
    h = raw_hex
    if h.endswith("0D0A0D0A"):
        h = h[:-4]
    try:
        bin_frame = bytes.fromhex(h)
    except ValueError:
        raise HTTPException(status_code=400, detail="raw_hex 不是合法十六进制")

    try:
        parsed = _parse_vitals_frame(bin_frame)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    record = models.TFFrame(
        raw_hex=h,
        source=source,
        **parsed,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


def fetch_recent_frames(db: Session, limit: int = 20):
    return (
        db.query(models.TFFrame)
        .order_by(models.TFFrame.created_at.desc())
        .limit(max(limit, 1))
        .all()
    )


__all__ = ["store_frame", "fetch_recent_frames"]
