"""FastAPI application entry-point for the TinyFrame backend."""

from fastapi import FastAPI

from . import models
from .db import engine
from .routes import router


models.Base.metadata.create_all(bind=engine)

app = FastAPI(title="TinyFrame Backend", version="1.0.0")
app.include_router(router)


@app.get("/health")
async def health_check():
	return {"status": "ok"}


__all__ = ["app"]
