import sqlite3
from datetime import datetime, timedelta, timezone
from pathlib import Path

from sqlalchemy import select

from app.db.database import SessionLocal, engine
from app.db.models import AlertRow, DeviceRow

DEMO_MESSAGES = [
    ("DEMO-001", "[H7 DEMO] Repeated reachability warning one"),
    ("DEMO-001", "[H7 DEMO] Repeated reachability warning two"),
    ("DEMO-002", "[H7 DEMO] Interface utilization notice"),
    ("RTR-106", "[H7 DEMO] Edge device status review"),
]


def database_path() -> Path:
    return Path(engine.url.database or "netpulse.db").resolve()


def create_backup(source_path: Path) -> Path:
    if not source_path.exists():
        raise FileNotFoundError(f"SQLite database not found: {source_path}")
    backup_dir = Path("backups")
    backup_dir.mkdir(exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    backup_path = backup_dir / f"netpulse-before-h7-alert-seed-{stamp}.db"
    with sqlite3.connect(source_path) as source, sqlite3.connect(backup_path) as target:
        source.backup(target)
    return backup_path


def main() -> None:
    path = database_path()
    backup = create_backup(path)
    created = skipped = 0
    with SessionLocal() as session:
        existing_devices = set(session.scalars(select(DeviceRow.device_id)))
        for device_id, message in DEMO_MESSAGES:
            if device_id not in existing_devices:
                raise RuntimeError(f"Demo alert references missing device: {device_id}")
            exists = session.scalar(select(AlertRow.id).where(AlertRow.message == message))
            if exists is not None:
                skipped += 1
                continue
            session.add(AlertRow(device_id=device_id, message=message,
                                 timestamp=datetime.now(timezone.utc).replace(tzinfo=None)
                                 - timedelta(seconds=len(DEMO_MESSAGES) - created)))
            created += 1
        session.commit()
    print(f"Database backup: {backup}")
    print(f"Demo alerts inserted={created}, skipped={skipped}; only H7 DEMO-marked rows are eligible for cleanup.")


if __name__ == "__main__":
    main()
