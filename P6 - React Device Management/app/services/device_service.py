from app.events import create_offline_alert
from app.models import DeviceCreate, DeviceResponse, DeviceStatus
import structlog

from app.repositories.contracts import DeviceRepository


class DeviceAlreadyExistsError(Exception):
    pass


class DeviceNotFoundError(Exception):
    pass


class DeviceService:
    def __init__(self, repository: DeviceRepository) -> None:
        self.repository = repository

    def register(self, device: DeviceCreate) -> DeviceResponse:
        if self.repository.get_device(device.device_id) is not None:
            raise DeviceAlreadyExistsError(device.device_id)
        result = self.repository.add_device(DeviceResponse(**device.model_dump()))
        structlog.get_logger("netpulse").info("device_registered", device_id=device.device_id)
        return result

    def list(self) -> list[DeviceResponse]:
        return self.repository.list_devices()

    def get(self, device_id: str) -> DeviceResponse:
        device = self.repository.get_device(device_id)
        if device is None:
            raise DeviceNotFoundError(device_id)
        return device

    def get_device(self, device_id: str) -> DeviceResponse:
        return self.get(device_id)

    def get_device_summary(self) -> dict[str, object]:
        devices = self.repository.list_devices()
        device_types = {device.device_type for device in devices}
        counts = {"online": 0, "offline": 0}
        for device in devices:
            counts[device.status] += 1
        return {"total_devices": len(devices), "online_count": counts["online"],
                "offline_count": counts["offline"], "device_types": sorted(device_types)}

    def update_status(self, device_id: str, status: DeviceStatus) -> DeviceResponse:
        current = self.repository.get_device(device_id)
        if current is None:
            raise DeviceNotFoundError(device_id)
        updated = self.repository.update_status(device_id, status)
        structlog.get_logger("netpulse").info("device_status_changed", device_id=device_id, status=status)
        if current.status == "online" and status == "offline":
            create_offline_alert(self.repository, device_id)
            structlog.get_logger("netpulse").info("offline_alert_created", device_id=device_id)
        return updated
