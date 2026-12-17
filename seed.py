from datetime import date, time
from sqlalchemy import select
from app.database import Base, engine, SessionLocal
from app.models import User, Venue, Event, Attendance

Base.metadata.create_all(engine)

with SessionLocal() as session:

    existing_user = session.scalar(select(User).limit(1))

    if existing_user:
        print("Тестовые данные уже существуют!")

    else:

        user1 = User(
            username="ivan",
            email="ivan@example.com",
            password_hash="SEED_ONLY_NOT_A_REAL_HASH",
            role="user"
        )

        user2 = User(
            username="maria",
            email="maria@example.com",
            password_hash="SEED_ONLY_NOT_A_REAL_HASH",
            role="user"
        )

        admin = User(
            username="admin",
            email="admin@example.com",
            password_hash="SEED_ONLY_NOT_A_REAL_HASH",
            role="admin"
        )

        venue1 = Venue(
            name="Клуб Сцена",
            address="ул. Музыкальная, 10"
        )

        venue2 = Venue(
            name="Концертный зал",
            address="ул. Центральная, 5"
        )

        session.add_all([
            user1,
            user2,
            admin,
            venue1,
            venue2
        ])


        session.flush()

        event1 = Event(
            title="Вечер живой музыки",
            description="Большой вечер живой музыки и новых знакомств.",
            event_date=date(2027, 1, 20),
            event_time=time(19, 0),
            creator_id=user1.id,
            venue_id=venue1.id,
            telegram_url=None
        )

        event2 = Event(
            title="Большой рок-концерт",
            description="Выступления рок-групп и живой звук.",
            event_date=date(2027, 1, 25),
            event_time=time(20, 0),
            creator_id=user2.id,
            venue_id=venue2.id,
            telegram_url=None
        )

        session.add_all([event1, event2])

        session.flush()

        attendance1 = Attendance(
            user_id=user1.id,
            event_id=event1.id
        )

        attendance2 = Attendance(
            user_id=user2.id,
            event_id=event1.id
        )

        attendance3 = Attendance(
            user_id=admin.id,
            event_id=event1.id
        )

        attendance4 = Attendance(
            user_id=user1.id,
            event_id=event2.id
        )

        session.add_all([
            attendance1,
            attendance2,
            attendance3,
            attendance4
        ])

        session.commit()

        print("Тестовые данные успешно добавлены!")