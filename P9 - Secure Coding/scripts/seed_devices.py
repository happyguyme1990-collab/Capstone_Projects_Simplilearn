import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.db.database import Base, SessionLocal, engine
from app.db import models as db_models  # noqa: F401 - register ORM tables
from app.db.models import DeviceRow
from app.models import DeviceCreate
from app.repositories.sqlalchemy_device_repository import SQLAlchemyDeviceRepository
from app.services.device_service import DeviceAlreadyExistsError, DeviceService

SEED_ROWS = [
    ("Cisco-Core-Router-01", "router", "192.168.60.11", "online"),
    ("Branch-Router-02", "router", "192.168.60.12", "offline"),
    ("Office-Router-03", "router", "192.168.60.13", "online"),
    ("Edge-Router-04", "router", "192.168.60.14", "online"),
    ("Lab-Router-05", "router", "192.168.60.15", "offline"),
    ("Cisco-Edge-Switch-01", "switch", "10.20.60.21", "online"),
    ("Floor-Switch-02", "switch", "10.20.60.22", "online"),
    ("Branch-Switch-03", "switch", "10.20.60.23", "offline"),
    ("Lab-Switch-04", "switch", "10.20.60.24", "online"),
    ("Access-Switch-05", "switch", "10.20.60.25", "online"),
    ("App-Server-01", "server", "172.16.60.31", "online"),
    ("Database-Server-02", "server", "172.16.60.32", "online"),
    ("Backup-Server-03", "server", "172.16.60.33", "offline"),
    ("File-Server-04", "server", "172.16.60.34", "online"),
    ("Monitoring-Server-05", "server", "172.16.60.35", "online"),
]


def main() -> None:
    Base.metadata.create_all(bind=engine)
    inserted = skipped = 0
    with SessionLocal() as session:
        repository = SQLAlchemyDeviceRepository(session)
        service = DeviceService(repository)
        for index, (name, device_type, ip, status) in enumerate(SEED_ROWS, 1):
            exists = session.query(DeviceRow).filter(
                (DeviceRow.name == name) | (DeviceRow.ip_address == ip)
            ).first()
            if exists:
                skipped += 1
                continue
            device_id = f"DEMO-{index:03d}"
            if repository.get_device(device_id):
                skipped += 1
                continue
            try:
                service.register(DeviceCreate(device_id=device_id, name=name, device_type=device_type,
                                              ip_address=ip, status="online"))
                if status == "offline":
                    service.update_status(device_id, "offline")
                inserted += 1
            except DeviceAlreadyExistsError:
                skipped += 1
        session.commit()
    print(f"Seed complete: inserted={inserted}, skipped={skipped}")


if __name__ == "__main__":
    main()
