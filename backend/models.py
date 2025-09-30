"""SQLAlchemy models for TinyFrame data persistence."""

from datetime import datetime

from sqlalchemy import Column, DateTime, Integer, LargeBinary, String
from sqlalchemy.orm import declarative_base


Base = declarative_base()


class TFFrame(Base):
	"""Represents a parsed TinyFrame message stored in the database."""

	__tablename__ = "tf_frames"

	id = Column(Integer, primary_key=True, autoincrement=True)
	frame_id = Column(Integer, index=True, nullable=True)
	frame_type = Column(Integer, index=True, nullable=True)
	payload_len = Column(Integer, nullable=True)
	payload = Column(LargeBinary, nullable=True)
	raw_hex = Column(String(256), nullable=True)
	header_checksum = Column(Integer, nullable=True)
	payload_checksum = Column(Integer, nullable=True)
	presence = Column(Integer, nullable=True)
	respiration_bpm = Column(Integer, nullable=True)
	heart_rate_bpm = Column(Integer, nullable=True)
	distance_min_cm = Column(Integer, nullable=True)
	distance_max_cm = Column(Integer, nullable=True)
	motion_level = Column(Integer, nullable=True)
	amplitude = Column(Integer, nullable=True)
	reserved = Column(String(32), nullable=True)
	source = Column(String(64), default="local", nullable=False)
	created_at = Column(DateTime, default=datetime.utcnow, nullable=False)


__all__ = ["Base", "TFFrame"]
