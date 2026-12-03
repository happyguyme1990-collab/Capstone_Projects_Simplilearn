from typing import Annotated

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.db.database import get_session
from app.auth import get_current_user, require_admin
from app.models import (AlertResponse, DeviceAnalyticsResponse, DeviceCreate, DeviceResponse,
                        DeviceStatus, DeviceSummary, StatusUpdate)
from app.repositories.analytics_repository import AnalyticsRepository
from app.repositories.sqlalchemy_device_repository import SQLAlchemyDeviceRepository
from app.services.device_service import DeviceService, DeviceNotFoundError
from app.services.probe import simulate_device_probe
import structlog

router = APIRouter(dependencies=[Depends(get_current_user)])
logger = structlog.get_logger("netpulse")
DEFAULT_PAGE_SIZE = 20


def get_device_service(session: Annotated[Session, Depends(get_session, scope="function")]) -> DeviceService:
    return DeviceService(SQLAlchemyDeviceRepository(session))


ServiceDep = Annotated[DeviceService, Depends(get_device_service)]


@router.post("/devices", response_model=DeviceResponse, status_code=status.HTTP_201_CREATED,
             responses={409: {"description": "A device with this ID already exists."}},
             dependencies=[Depends(require_admin)])
def register_device(device: DeviceCreate, service: ServiceDep) -> DeviceResponse:
    logger.info("device_registration_requested", device_id=device.device_id)
    return service.register(device)


@router.get("/devices/summary", response_model=DeviceSummary)
def device_summary(service: ServiceDep) -> dict[str, object]:
    return service.get_device_summary()


@router.get("/analytics/devices", response_model=DeviceAnalyticsResponse)
def device_analytics(session: Annotated[Session, Depends(get_session, scope="function")]) -> dict[str, object]:
    return AnalyticsRepository(session).get_device_analytics()


@router.get("/devices", response_model=list[DeviceResponse])
def list_devices(
    service: ServiceDep,
    status_filter: Annotated[DeviceStatus | None, Query(alias="status")] = None,
    device_type: str | None = None,
    search: str | None = None,
    limit: int | None = Query(default=None, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> list[DeviceResponse]:
    devices = service.list()
    if status_filter:
        devices = [device for device in devices if device.status == status_filter]
    if device_type:
        devices = [device for device in devices if device.device_type == device_type]
    if search:
        folded = search.casefold()
        devices = [device for device in devices if folded in device.name.casefold()]
    devices.sort(key=lambda device: device.device_id)
    if limit is not None or offset:
        page_size = limit if limit is not None else DEFAULT_PAGE_SIZE
        devices = devices[offset:offset + page_size]
    return devices


@router.get("/alerts", response_model=list[AlertResponse])
def list_alerts(service: ServiceDep) -> list[AlertResponse]:
    return service.repository.list_alerts()


@router.get("/devices/{device_id}/probe")
async def probe_device(device_id: str, service: ServiceDep) -> dict[str, str | bool]:
    service.get_device(device_id)
    return await simulate_device_probe(device_id)


@router.get("/devices/{device_id}", response_model=DeviceResponse,
            responses={404: {"description": "Device not found."}})
def get_device(device_id: str, service: ServiceDep) -> DeviceResponse:
    return service.get(device_id)


@router.patch("/devices/{device_id}/status", response_model=DeviceResponse,
              responses={404: {"description": "Device not found."}},
              dependencies=[Depends(require_admin)])
def update_device_status(device_id: str, update: StatusUpdate, service: ServiceDep) -> DeviceResponse:
    return service.update_status(device_id, update.status)
