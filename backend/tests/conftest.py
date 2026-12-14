import os
import sys
from pathlib import Path

from dotenv import load_dotenv

backend = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(backend))
load_dotenv(backend / '.env.test', override=True)

from sqlalchemy.engine import make_url

# 測試清除資料前，明確拒絕非測試資料庫。
if make_url(os.environ['DATABASE_URL']).database != 'campus_task_test':
    raise RuntimeError('Tests may run only against campus_task_test.')

import pytest
from fastapi.testclient import TestClient
from app.database import Base, SessionLocal, engine
from app.main import app, auth_requests


@pytest.fixture
def client():
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        for table in reversed(Base.metadata.sorted_tables):
            db.execute(table.delete())
        db.commit()
    auth_requests.clear()
    with TestClient(app) as test_client:
        yield test_client
