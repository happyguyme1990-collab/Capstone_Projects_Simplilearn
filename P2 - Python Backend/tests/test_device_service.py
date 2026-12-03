import asyncio

import pytest

from app.models import DeviceCreate
from app.repositories.device_repository import InMemoryDeviceRepository
from app.services.device_service import DeviceAlreadyExistsError, DeviceNotFoundError, DeviceService
from app.services.probe import simulate_device_probe


@pytest.fixture
def service():
    return DeviceService(InMemoryDeviceRepository())


def device(device_id="RTR-101", status="online", device_type="router"):
    return DeviceCreate(device_id=device_id, name="Branch Router", device_type=device_type,
                        ip_address="192.168.10.1", status=status)


def test_register_duplicate_and_missing_rules(service):
    service.register(device())
    with pytest.raises(DeviceAlreadyExistsError):
        service.register(device())
    with pytest.raises(DeviceNotFoundError):
        service.get("missing")


def test_empty_and_populated_summary(service):
    assert service.get_device_summary() == {"total_devices": 0, "online_count": 0,
                                            "offline_count": 0, "device_types": []}
    service.register(device())
    service.register(device("SW-102", "offline", "switch"))
    assert service.get_device_summary() == {"total_devices": 2, "online_count": 1,
                                            "offline_count": 1, "device_types": ["router", "switch"]}


def test_initial_offline_registration_does_not_alert(service):
    service.register(device(status="offline"))
    assert service.repository.list_alerts() == []


def test_transition_alerts_once(service):
    service.register(device())
    service.update_status("RTR-101", "offline")
    service.update_status("RTR-101", "offline")
    alerts = service.repository.list_alerts()
    assert len(alerts) == 1 and alerts[0].device_id == "RTR-101"
    assert alerts[0].timestamp.tzinfo is not None


def test_probe_is_simulated():
    assert asyncio.run(simulate_device_probe("RTR-TEST")) == {
        "device_id": "RTR-TEST", "reachable": True, "simulated": True
    }
