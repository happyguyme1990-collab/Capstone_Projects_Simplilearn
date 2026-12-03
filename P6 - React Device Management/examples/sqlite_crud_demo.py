from tempfile import TemporaryDirectory
from pathlib import Path

from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.db.database import Base
from app.db.models import DeviceRow


def main() -> None:
    with TemporaryDirectory(prefix="netpulse-crud-") as directory:
        engine = create_engine(f"sqlite:///{Path(directory) / 'demo.db'}")
        Base.metadata.create_all(engine)
        with Session(engine) as session:
            session.add(DeviceRow(device_id="CRUD-DEMO", name="CRUD Demo", device_type="server",
                                  ip_address="192.0.2.1", status="online"))
            session.commit()
            print("Create: added CRUD-DEMO")
            print("Read: ", session.scalar(select(DeviceRow).where(DeviceRow.device_id == "CRUD-DEMO")).name)
            row = session.get(DeviceRow, "CRUD-DEMO")
            row.status = "offline"
            session.commit()
            print("Update: set CRUD-DEMO offline")
            session.delete(row)
            session.commit()
            print("Delete: removed CRUD-DEMO with session.delete() from this temporary database")
        engine.dispose()


if __name__ == "__main__":
    main()
