import pytest

from app.models import DeviceCreate
from app.repositories.device_repository import InMemoryDeviceRepository
from app.services.device_service import DeviceAlreadyExistsError, DeviceNotFoundError, DeviceService


@pytest.fixture
def service() -> DeviceService:
    return DeviceService(InMemoryDeviceRepository())


def device(device_id: str = "RTR-101", status: str = "online") -> DeviceCreate:
    return DeviceCreate(device_id=device_id, name="Branch Router", device_type="router",
                        ip_address="192.168.10.1", status=status)


def test_register_and_list_device(service: DeviceService) -> None:
    created = service.register(device())
    assert created.device_id == "RTR-101"
    assert service.list() == [created]


def test_duplicate_registration_raises(service: DeviceService) -> None:
    service.register(device())
    with pytest.raises(DeviceAlreadyExistsError):
        service.register(device())


def test_missing_device_raises(service: DeviceService) -> None:
    with pytest.raises(DeviceNotFoundError):
        service.get("missing")
    with pytest.raises(DeviceNotFoundError):
        service.update_status("missing", "offline")


def test_initial_offline_registration_does_not_alert(service: DeviceService) -> None:
    service.register(device(status="offline"))
    assert service.repository.list_alerts() == []


def test_online_to_offline_alerts_once_even_on_repeat(service: DeviceService) -> None:
    service.register(device())
    service.update_status("RTR-101", "offline")
    service.update_status("RTR-101", "offline")
    alerts = service.repository.list_alerts()
    assert len(alerts) == 1
    assert alerts[0].device_id == "RTR-101"
    assert alerts[0].timestamp.tzinfo is not None
