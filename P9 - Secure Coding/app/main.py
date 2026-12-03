import re
import time
import uuid
import os
from contextlib import asynccontextmanager

import structlog
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.db.database import Base, engine
from app.db import models as db_models  # noqa: F401 - registers ORM tables
from app.db.models import AlertRow
from app.config import CORS_ORIGINS
from app.logging_config import configure_logging
from app.repositories.sqlalchemy_device_repository import SQLAlchemyDeviceRepository  # noqa: F401
from app.routes.devices import router
from app.routes.auth import router as auth_router
from app.services.device_service import DeviceAlreadyExistsError, DeviceNotFoundError

configure_logging()


@asynccontextmanager
async def lifespan(_: FastAPI):
    if os.getenv("NETPULSE_SKIP_CREATE_ALL") != "1":
        Base.metadata.create_all(bind=engine)
        for index in AlertRow.__table__.indexes:
            index.create(bind=engine, checkfirst=True)
    yield


app = FastAPI(title="NetPulse Network Monitoring API", version="1.0.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=False,
    allow_methods=["GET", "POST", "PATCH", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "X-Request-ID"],
    expose_headers=["X-Request-ID"],
)
app.include_router(router)
app.include_router(auth_router)
logger = structlog.get_logger("netpulse")
SAFE_REQUEST_ID = re.compile(r"^[A-Za-z0-9_-]{1,64}$")


@app.middleware("http")
async def request_tracing(request: Request, call_next):
    structlog.contextvars.clear_contextvars()
    supplied = request.headers.get("X-Request-ID", "")
    request_id = supplied if SAFE_REQUEST_ID.fullmatch(supplied) else uuid.uuid4().hex
    structlog.contextvars.bind_contextvars(request_id=request_id)
    started = time.perf_counter()
    status_code = 500
    try:
        response = await call_next(request)
        status_code = response.status_code
        response.headers["X-Request-ID"] = request_id
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        return response
    except Exception as exc:
        logger.exception("request_failed", error_type=type(exc).__name__)
        raise
    finally:
        route = request.scope.get("route")
        path = getattr(route, "path", request.url.path)
        logger.info("request_completed", method=request.method, path=path,
                    status_code=status_code, duration_ms=round((time.perf_counter() - started) * 1000, 2))
        structlog.contextvars.clear_contextvars()


@app.exception_handler(DeviceAlreadyExistsError)
async def duplicate_device_handler(request: Request, exc: DeviceAlreadyExistsError) -> JSONResponse:
    device_id = str(exc)
    logger.warning("domain_error", error_type="DeviceAlreadyExistsError", device_id=device_id)
    return JSONResponse(status_code=409, content={"detail": f"Device '{device_id}' already exists"})


@app.exception_handler(DeviceNotFoundError)
async def missing_device_handler(request: Request, exc: DeviceNotFoundError) -> JSONResponse:
    device_id = str(exc)
    logger.warning("domain_error", error_type="DeviceNotFoundError", device_id=device_id)
    return JSONResponse(status_code=404, content={"detail": f"Device '{device_id}' not found"})


@app.get("/health", tags=["health"])
def health() -> dict[str, str]:
    return {"status": "ok"}
