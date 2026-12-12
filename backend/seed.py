"""Seed the SQLite database with demo accounts and realistic upcoming events."""

from datetime import datetime, timedelta, timezone

from app.config import settings
from app.database import Database
from app.repositories.event_repo import EventRepository
from app.repositories.user_repo import UserRepository
from app.security import hash_password


def _future_iso(days: int, hour: int = 18) -> str:
    dt = (datetime.now(timezone.utc) + timedelta(days=days)).replace(
        hour=hour, minute=0, second=0, microsecond=0
    )
    return dt.isoformat()


def seed_database(db_path: str | None = None) -> None:
    """Idempotently populate demo admin/user accounts and sample upcoming events."""
    db = Database(db_path or settings.database_path)
    db.initialize()

    user_repo = UserRepository(db)
    event_repo = EventRepository(db)

    demo_users = [
        ("Admin Manager", "admin@eventbook.com", "Admin@123", "admin"),
        ("Arnav Majithia", "user@eventbook.com", "User@123", "user"),
    ]
    for name, email, password, role in demo_users:
        if user_repo.find_by_email(email) is None:
            user_repo.create(
                name=name,
                email=email,
                password_hash=hash_password(password),
                role=role,
            )

    demo_events = [
        {
            "event_code": "CON-2026-01",
            "name": "Arijit Singh Live Symphony Tour",
            "venue": "Jawaharlal Nehru Stadium, New Delhi",
            "category": "concert",
            "date_time": _future_iso(7, 19),
            "ticket_price": 2499.0,
            "seats_available": 140,
        },
        {
            "event_code": "CONF-2026-02",
            "name": "India AI & Systems Engineering Summit",
            "venue": "Bangalore International Exhibition Centre",
            "category": "conference",
            "date_time": _future_iso(12, 9),
            "ticket_price": 3999.0,
            "seats_available": 85,
        },
        {
            "event_code": "SPT-2026-03",
            "name": "Premier T20 Night Clash",
            "venue": "M. Chinnaswamy Stadium, Bengaluru",
            "category": "sports",
            "date_time": _future_iso(16, 19),
            "ticket_price": 1750.0,
            "seats_available": 42,
        },
        {
            "event_code": "THT-2026-04",
            "name": "The Glass Menagerie — Stage Revival",
            "venue": "Prithvi Theatre, Mumbai",
            "category": "theatre",
            "date_time": _future_iso(20, 18),
            "ticket_price": 850.0,
            "seats_available": 18,
        },
        {
            "event_code": "CON-2026-05",
            "name": "Midnight Jazz & Blues Collective",
            "venue": "Bharat Bhavan Amphitheatre, Bhopal",
            "category": "concert",
            "date_time": _future_iso(24, 20),
            "ticket_price": 1200.0,
            "seats_available": 0,
        },
        {
            "event_code": "CONF-2026-06",
            "name": "Cloud-Native & Distributed Systems Workshop",
            "venue": "HICC Novotel, Hyderabad",
            "category": "conference",
            "date_time": _future_iso(30, 10),
            "ticket_price": 1999.0,
            "seats_available": 60,
        },
    ]

    for ev in demo_events:
        if event_repo.find_by_code(ev["event_code"]) is None:
            event_repo.create(ev)

    print(f"Database seeded successfully at {db.db_path}")
    print("  Admin login: admin@eventbook.com / Admin@123")
    print("  User login:  user@eventbook.com  / User@123")


if __name__ == "__main__":
    seed_database()
