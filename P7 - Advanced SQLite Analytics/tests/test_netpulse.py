import asyncio
import json

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import AlertRow, DeviceRow
from app.logging_config import redact_sensitive_fields
from app.logging_config import configure_logging
from app.models import DeviceCreate
from app.repositories.sqlalchemy_device_repository import SQLAlchemyDeviceRepository
from app.services.device_service import DeviceAlreadyExistsError, DeviceNotFoundError, DeviceService
from app.services.probe import simulate_device_probe


def create_device(client, device_id="RTR-101", name="Branch Router", status="online"):
    return client.post("/devices", json={"device_id": device_id, "name": name, "device_type": "router",
                                        "ip_address": "192.168.10.1", "status": status})


def test_empty_and_populated_summary(client):
    assert client.get("/devices/summary").json() == {
        "total_devices": 0, "online_count": 0, "offline_count": 0, "device_types": []
    }
    create_device(client, "RTR-101")
    client.post("/devices", json={"device_id": "SW-102", "name": "Office Switch", "device_type": "switch",
                                  "ip_address": "192.168.10.2", "status": "offline"})
    summary = client.get("/devices/summary").json()
    assert summary == {"total_devices": 2, "online_count": 1, "offline_count": 1,
                       "device_types": ["router", "switch"]}


def test_http_errors_and_probe(client):
    assert create_device(client).status_code == 201
    assert create_device(client).status_code == 409
    assert client.get("/devices/unknown").status_code == 404
    assert client.patch("/devices/RTR-101/status", json={"status": "unknown"}).status_code == 422
    assert client.get("/devices/RTR-101/probe").json() == {
        "device_id": "RTR-101", "reachable": True, "simulated": True
    }
    assert client.get("/devices/RTR-101").json()["status"] == "online"


def test_query_filters_and_pagination(client):
    create_device(client, "RTR-A", "Cisco Router")
    client.post("/devices", json={"device_id": "SW-B", "name": "Floor Switch", "device_type": "switch",
                                  "ip_address": "192.168.10.2", "status": "offline"})
    assert len(client.get("/devices?status=offline").json()) == 1
    assert len(client.get("/devices?device_type=router").json()) == 1
    assert len(client.get("/devices?search=Cisco").json()) == 1
    assert client.get("/devices?limit=101").status_code == 422
    assert client.get("/devices?limit=0").status_code == 422
    assert client.get("/devices?offset=-1").status_code == 422


def test_alert_atomic_transition_and_persistence(client, test_session_factory):
    create_device(client)
    first = client.patch("/devices/RTR-101/status", json={"status": "offline"})
    second = client.patch("/devices/RTR-101/status", json={"status": "offline"})
    assert first.status_code == second.status_code == 200
    assert len(client.get("/alerts").json()) == 1
    with test_session_factory() as session:
        assert session.get(DeviceRow, "RTR-101").status == "offline"
        assert len(session.scalars(select(AlertRow)).all()) == 1


def test_transaction_rollback_keeps_status_and_alert_together(test_session_factory):
    with test_session_factory() as session:
        repo = SQLAlchemyDeviceRepository(session)
        service = DeviceService(repo)
        service.register(DeviceCreate(device_id="ROLLBACK-1", name="Rollback Router", device_type="router",
                                      ip_address="192.0.2.10", status="online"))
        session.commit()
    session = test_session_factory()
    try:
        DeviceService(SQLAlchemyDeviceRepository(session)).update_status("ROLLBACK-1", "offline")
        raise RuntimeError("injected failure before commit")
    except RuntimeError:
        session.rollback()
    finally:
        session.close()
    with test_session_factory() as verify:
        assert verify.get(DeviceRow, "ROLLBACK-1").status == "online"
        assert list(verify.scalars(select(AlertRow).where(AlertRow.device_id == "ROLLBACK-1"))) == []


def test_probe_simulation():
    assert asyncio.run(simulate_device_probe("RTR-TEST")) == {
        "device_id": "RTR-TEST", "reachable": True, "simulated": True
    }


def test_request_id_headers_and_invalid_header(client):
    generated = client.get("/health").headers["x-request-id"]
    assert 1 <= len(generated) <= 64
    supplied = client.get("/health", headers={"X-Request-ID": "lab-trace-101"})
    assert supplied.headers["x-request-id"] == "lab-trace-101"
    invalid = client.get("/health", headers={"X-Request-ID": "bad id"})
    assert invalid.headers["x-request-id"] != "bad id"


def test_structured_logs_and_domain_error_warning(client, capsys):
    configure_logging()
    response = create_device(client, "LOG-101")
    assert response.headers["x-request-id"]
    client.get("/devices/unknown-404", headers={"X-Request-ID": "trace-test-404"})
    lines = [line for line in capsys.readouterr().out.splitlines() if line.startswith("{")]
    records = [json.loads(line) for line in lines]
    registered = next(record for record in records if record.get("event") == "device_registered")
    assert registered["level"] == "info" and registered["device_id"] == "LOG-101"
    assert "timestamp" in registered
    warning = next(record for record in records if record.get("event") == "domain_error")
    assert warning["level"] == "warning" and warning["request_id"] == "trace-test-404"
    complete = next(record for record in records if record.get("event") == "request_completed"
                    and record.get("request_id") == "trace-test-404")
    assert complete["status_code"] == 404 and "duration_ms" in complete


def test_redaction_masks_exact_sensitive_fields():
    result = redact_sensitive_fields(None, "info", {"event": "sample", "token": "DEMO-DO-NOT-USE",
                                                     "device_id": "RTR-TEST"})
    rendered = json.dumps(result)
    assert "DEMO-DO-NOT-USE" not in rendered
    assert result["token"] == "***" and result["device_id"] == "RTR-TEST"


