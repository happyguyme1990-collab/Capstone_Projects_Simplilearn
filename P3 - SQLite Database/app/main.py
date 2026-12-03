import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.db.database import Base, engine
from app.db import models as db_models  # noqa: F401
from app.routes.devices import router
from app.services.device_service import DeviceAlreadyExistsError, DeviceNotFoundError


@asynccontextmanager
async def lifespan(_: FastAPI):
    if os.getenv("NETPULSE_SKIP_CREATE_ALL") != "1":
        Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(title="NetPulse Network Monitoring API", version="1.0.0", lifespan=lifespan)
app.include_router(router)


@app.exception_handler(DeviceAlreadyExistsError)
async def duplicate_device_handler(request: Request, exc: DeviceAlreadyExistsError) -> JSONResponse:
    return JSONResponse(status_code=409, content={"detail": f"Device '{exc}' already exists"})


@app.exception_handler(DeviceNotFoundError)
async def missing_device_handler(request: Request, exc: DeviceNotFoundError) -> JSONResponse:
    return JSONResponse(status_code=404, content={"detail": f"Device '{exc}' not found"})
