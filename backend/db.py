"""Database session management for the TinyFrame backend."""

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from .config import settings


engine = create_engine(settings.sqlalchemy_dsn, pool_pre_ping=True)

SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


def get_session():
	"""Context-managed session generator (useful outside of FastAPI)."""

	db = SessionLocal()
	try:
		yield db
	finally:
		db.close()
