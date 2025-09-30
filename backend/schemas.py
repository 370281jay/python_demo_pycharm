"""Pydantic schemas for validating TinyFrame payloads."""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field, validator


class TFFrameIn(BaseModel):
    """仅接收原始 15 字节生命体征帧十六进制字符串 (AA55......0D0A)."""
    raw_hex: str = Field(..., min_length=30, max_length=60, description="例如 AA55010F44040000B1000000000D0A")

    @validator("raw_hex")
    def normalize(cls, v: str):
        v = v.strip().replace(" ", "").upper()
        if any(c not in "0123456789ABCDEF" for c in v):
            raise ValueError("raw_hex 含非十六进制字符")
        return v


class TFFrameOut(BaseModel):
    id: int
    raw_hex: str
    presence: int
    respiration_bpm: int
    heart_rate_bpm: int
    distance_min_cm: int
    distance_max_cm: int
    motion_level: int
    amplitude: int
    reserved: str
    source: str
    created_at: datetime


__all__ = ["TFFrameIn", "TFFrameOut"]
