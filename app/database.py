import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase

DATABASE_URL = os.environ.get("DATABASE_URL")

if not DATABASE_URL:
    raise RuntimeError("не установлена переменная DATABASE_URL")

engine = create_engine(DATABASE_URL)

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)

class Base(DeclarativeBase):
    pass

#  $env:DATABASE_URL = "postgresql+psycopg://postgres:password@localhost:5432/db"
# python
# >>> from app.database import engine
# >>> with engine.connect() as connection: print(connection.exec_driver_sql("SELECT 1").scalar())
#  python -c "import secrets; print(secrets.token_urlsafe(32))"
# $env:SESSION_SECRET_KEY = "your_generated_secret_key_here"

def get_db():

    db = SessionLocal()

    try:
        yield db

    finally:
        db.close()