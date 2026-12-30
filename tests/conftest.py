import os
import tempfile

_tmp = tempfile.mkdtemp()
os.environ["DATABASE_URL"] = f"sqlite:///{_tmp}/test.db"
os.environ["MEDIA_DIR"] = f"{_tmp}/media"
os.environ["STATION_API_KEY"] = "test-key"

import pytest
from fastapi.testclient import TestClient

from app.main import app

HDR = {"X-API-Key": "test-key"}


@pytest.fixture()
def client():
    with TestClient(app) as c:
        yield c
