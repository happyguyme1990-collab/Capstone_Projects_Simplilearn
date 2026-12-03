from datetime import datetime, timedelta, timezone

from app.db.models import AlertRow, DeviceRow
from app.repositories.analytics_repository import AnalyticsRepository


def test_analytics_empty_database(client):
    response = client.get("/analytics/devices")
    assert response.status_code == 200
    data = response.json()
    assert data["total_devices"] == 0
    assert data["online_count"] == data["offline_count"] == data["total_alerts"] == 0
    assert data["by_device_type"] == []
    assert data["alerts_per_device"] == []
    assert data["repeated_alert_devices"] == []
    assert data["latest_alerts"] == []


def test_analytics_joins_grouping_having_latest_and_empty_alert_devices(test_session_factory):
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    with test_session_factory() as session:
        session.add_all([
            DeviceRow(device_id="RTR-1", name="Router 1", device_type="router",
                      ip_address="192.0.2.1", status="offline"),
            DeviceRow(device_id="SW-1", name="Switch 1", device_type="switch",
                      ip_address="192.0.2.2", status="online"),
            DeviceRow(device_id="SRV-1", name="Server 1", device_type="server",
                      ip_address="192.0.2.3", status="online"),
        ])
        session.flush()
        session.add_all([
            AlertRow(device_id="RTR-1", message="first alert", timestamp=now - timedelta(minutes=2)),
            AlertRow(device_id="RTR-1", message="latest alert", timestamp=now - timedelta(minutes=1)),
            AlertRow(device_id="SW-1", message="switch alert", timestamp=now),
        ])
        session.commit()
        result = AnalyticsRepository(session).get_device_analytics()
    assert (result["total_devices"], result["online_count"], result["offline_count"]) == (3, 2, 1)
    assert result["total_alerts"] == 3
    assert result["by_device_type"] == [
        {"device_type": "router", "online_count": 0, "offline_count": 1},
        {"device_type": "server", "online_count": 1, "offline_count": 0},
        {"device_type": "switch", "online_count": 1, "offline_count": 0},
    ]
    assert [(row["device_id"], row["alert_count"]) for row in result["alerts_per_device"]] == [
        ("RTR-1", 2), ("SW-1", 1), ("SRV-1", 0)
    ]
    assert [row["device_id"] for row in result["repeated_alert_devices"]] == ["RTR-1"]
    assert result["latest_alerts"][0]["message"] == "switch alert"
    assert {row["device_id"] for row in result["latest_alerts"]} == {"RTR-1", "SW-1"}


def test_analytics_endpoint_returns_latest_and_repeated_alerts(client):
    device = {"device_id": "RTR-A", "name": "Analytics Router", "device_type": "router",
              "ip_address": "192.0.2.15", "status": "online"}
    assert client.post("/devices", json=device).status_code == 201
    assert client.patch("/devices/RTR-A/status", json={"status": "offline"}).status_code == 200
    assert client.patch("/devices/RTR-A/status", json={"status": "online"}).status_code == 200
    client.patch("/devices/RTR-A/status", json={"status": "offline"})
    result = client.get("/analytics/devices").json()
    assert result["total_alerts"] == 2
    assert result["repeated_alert_devices"][0]["device_id"] == "RTR-A"
    assert result["latest_alerts"][0]["device_id"] == "RTR-A"
