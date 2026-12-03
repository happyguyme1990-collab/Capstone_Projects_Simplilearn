from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import AlertRow, DeviceRow
from app.models import AlertResponse, DeviceResponse, DeviceStatus


class SQLAlchemyDeviceRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    @staticmethod
    def _device(row: DeviceRow) -> DeviceResponse:
        return DeviceResponse(device_id=row.device_id, name=row.name, device_type=row.device_type,
                             ip_address=row.ip_address, status=row.status)

    @staticmethod
    def _alert(row: AlertRow) -> AlertResponse:
        return AlertResponse(device_id=row.device_id, message=row.message, timestamp=row.timestamp)

    def add_device(self, device: DeviceResponse) -> DeviceResponse:
        self.session.add(DeviceRow(**device.model_dump()))
        self.session.flush()
        return device

    def list_devices(self) -> list[DeviceResponse]:
        return [self._device(row) for row in self.session.scalars(select(DeviceRow).order_by(DeviceRow.device_id))]

    def get_device(self, device_id: str) -> DeviceResponse | None:
        row = self.session.get(DeviceRow, device_id)
        return self._device(row) if row else None

    def update_status(self, device_id: str, status: DeviceStatus) -> DeviceResponse | None:
        row = self.session.get(DeviceRow, device_id)
        if row is None:
            return None
        row.status = status
        self.session.flush()
        return self._device(row)

    def save_alert(self, alert: AlertResponse) -> AlertResponse:
        self.session.add(AlertRow(device_id=alert.device_id, message=alert.message, timestamp=alert.timestamp))
        self.session.flush()
        return alert

    def list_alerts(self) -> list[AlertResponse]:
        rows = self.session.scalars(select(AlertRow).order_by(AlertRow.id))
        return [self._alert(row) for row in rows]
