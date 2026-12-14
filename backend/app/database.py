import os
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

load_dotenv(Path(__file__).resolve().parents[1] / '.env')
database_url = os.environ.get('DATABASE_URL', '')
if not database_url.startswith('mysql+pymysql://'):
    raise RuntimeError('請設定 MariaDB DATABASE_URL，參考 backend/.env.example。')

engine = create_engine(
    database_url,
    pool_pre_ping=True,
    pool_recycle=1800,
    pool_size=5,
    max_overflow=2,
    connect_args={'connect_timeout': 10},
)
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


def get_db():
    with SessionLocal() as session:
        yield session
