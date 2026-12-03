import os

from sqlalchemy import select

from app.db.database import SessionLocal
from app.db.models import UserRow
from app.security import hash_password


def seed_users(session, passwords: dict[str, str]) -> tuple[int, int]:
    inserted = 0
    skipped = 0
    for username, role, key in (
        ("admin", "admin", "DEMO_ADMIN_PASSWORD"),
        ("viewer", "viewer", "DEMO_VIEWER_PASSWORD"),
    ):
        password = passwords.get(key, "")
        if len(password) < 12:
            raise ValueError(f"{key} must contain at least 12 characters")
        user = session.scalar(select(UserRow).where(UserRow.username == username))
        if user:
            skipped += 1
            continue
        session.add(UserRow(username=username, role=role, is_active=True,
                            hashed_password=hash_password(password)))
        inserted += 1
    session.commit()
    return inserted, skipped


def main() -> None:
    passwords = {
        "DEMO_ADMIN_PASSWORD": os.getenv("DEMO_ADMIN_PASSWORD", ""),
        "DEMO_VIEWER_PASSWORD": os.getenv("DEMO_VIEWER_PASSWORD", ""),
    }
    with SessionLocal() as session:
        inserted, skipped = seed_users(session, passwords)
    print(f"Demo users created: {inserted}; existing users left unchanged: {skipped}")


if __name__ == "__main__":
    main()
