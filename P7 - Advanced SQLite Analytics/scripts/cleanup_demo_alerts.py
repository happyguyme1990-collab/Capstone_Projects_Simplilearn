from sqlalchemy import delete

from app.db.database import SessionLocal
from app.db.models import AlertRow


def main() -> None:
    with SessionLocal() as session:
        result = session.execute(delete(AlertRow).where(AlertRow.message.like("[H7 DEMO] %")))
        session.commit()
        print(f"Removed {result.rowcount or 0} H7 demo alerts; other alerts were preserved.")


if __name__ == "__main__":
    main()
