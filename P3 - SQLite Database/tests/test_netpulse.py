import asyncio

import pytest
from sqlalchemy import select

from app.db.models import AlertRow, DeviceRow
from app.models import DeviceCreate
from app.repositories.sqlalchemy_device_repository import SQLAlchemyDeviceRepository
from app.services.device_service import DeviceAlreadyExistsError, DeviceNotFoundError, DeviceService
from app.services.probe import simulate_device_probe


def test_service_crud_summary_and_domain_errors(test_session_factory):
    with test_session_factory() as session:
        service = DeviceService(SQLAlchemyDeviceRepository(session))
        assert service.get_device_summary() == {"total_devices": 0, "online_count": 0,
                                                "offline_count": 0, "device_types": []}
        device = DeviceCreate(device_id="RTR-101", name="Branch Router", device_type="router",
                              ip_address="192.168.10.1", status="online")
        service.register(device)
        session.commit()
        assert service.get("RTR-101").name == "Branch Router"
        with pytest.raises(DeviceAlreadyExistsError):
            service.register(device)
        service.update_status("RTR-101", "offline")
        session.commit()
        assert service.get_device_summary()["offline_count"] == 1
        with pytest.raises(DeviceNotFoundError):
            service.get("missing")


def test_api_endpoints_and_alert_transition(client, test_session_factory):
    response = client.post("/devices", json={"device_id": "RTR-101", "name": "Branch Router",
                                             "device_type": "router", "ip_address": "192.168.10.1"})
    assert response.status_code == 201
    assert client.get("/devices/RTR-101").status_code == 200
    client.patch("/devices/RTR-101/status", json={"status": "offline"})
    client.patch("/devices/RTR-101/status", json={"status": "offline"})
    assert len(client.get("/alerts").json()) == 1
    with test_session_factory() as session:
        assert session.get(DeviceRow, "RTR-101").status == "offline"
        assert len(session.scalars(select(AlertRow)).all()) == 1


def test_rollback_keeps_status_and_alert_atomic(test_session_factory):
    with test_session_factory() as session:
        service = DeviceService(SQLAlchemyDeviceRepository(session))
        service.register(DeviceCreate(device_id="ROLLBACK-1", name="Router", device_type="router",
                                      ip_address="192.0.2.1"))
        session.commit()
        service.update_status("ROLLBACK-1", "offline")
        session.rollback()
    with test_session_factory() as session:
        assert session.get(DeviceRow, "ROLLBACK-1").status == "online"
        assert list(session.scalars(select(AlertRow))) == []


def test_simulated_probe():
    assert asyncio.run(simulate_device_probe("RTR-TEST")) == {
        "device_id": "RTR-TEST", "reachable": True, "simulated": True
    }
