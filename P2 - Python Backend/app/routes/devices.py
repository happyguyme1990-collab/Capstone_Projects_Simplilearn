from fastapi import APIRouter, Depends, HTTPException, status

from app.models import AlertResponse, DeviceCreate, DeviceResponse, StatusUpdate, DeviceSummary
from app.repositories.device_repository import InMemoryDeviceRepository
from app.services.device_service import DeviceAlreadyExistsError, DeviceNotFoundError, DeviceService
from app.services.probe import simulate_device_probe

router = APIRouter()
repository = InMemoryDeviceRepository()
service = DeviceService(repository)


def get_service() -> DeviceService:
    return service


@router.post("/devices", response_model=DeviceResponse, status_code=status.HTTP_201_CREATED,
             responses={409: {"description": "Duplicate device ID"}})
def register_device(device: DeviceCreate, service: DeviceService = Depends(get_service)) -> DeviceResponse:
    return service.register(device)


@router.get("/devices/summary", response_model=DeviceSummary)
def device_summary(service: DeviceService = Depends(get_service)) -> dict[str, object]:
    return service.get_device_summary()


@router.get("/devices", response_model=list[DeviceResponse])
def list_devices(service: DeviceService = Depends(get_service)) -> list[DeviceResponse]:
    return service.list()


@router.get("/devices/{device_id}", response_model=DeviceResponse,
            responses={404: {"description": "Device not found"}})
def get_device(device_id: str, service: DeviceService = Depends(get_service)) -> DeviceResponse:
    return service.get(device_id)


@router.patch("/devices/{device_id}/status", response_model=DeviceResponse,
              responses={404: {"description": "Device not found"}})
def update_device_status(device_id: str, update: StatusUpdate,
                         service: DeviceService = Depends(get_service)) -> DeviceResponse:
    return service.update_status(device_id, update.status)


@router.get("/alerts", response_model=list[AlertResponse])
def list_alerts() -> list[AlertResponse]:
    return repository.list_alerts()


@router.get("/devices/{device_id}/probe")
async def probe_device(device_id: str, service: DeviceService = Depends(get_service)):
    service.get_device(device_id)
    return await simulate_device_probe(device_id)
