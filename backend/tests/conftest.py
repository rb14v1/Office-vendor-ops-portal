import os

os.environ["MONGO_URL"] = os.getenv("MONGO_URL", "mongodb://localhost:27017")
os.environ["MONGO_DB"] = os.getenv("MONGO_TEST_DB", "office_vendor_ops_test")
os.environ["JWT_SECRET"] = os.getenv("JWT_SECRET", "test-secret-key-that-is-long-enough-123")
os.environ["CORS_ORIGINS"] = "http://localhost:5173"

import pymongo  # noqa: E402
import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.config import get_settings  # noqa: E402
from app.main import create_app  # noqa: E402

assert get_settings().mongo_db.endswith("_test"), "Tests must run against a *_test database"


@pytest.fixture(scope="session")
def mongo_db():
    settings = get_settings()
    client = pymongo.MongoClient(settings.mongo_url, serverSelectionTimeoutMS=3000)
    yield client[settings.mongo_db]
    client.close()


@pytest.fixture(scope="session")
def client():
    with TestClient(create_app()) as test_client:
        yield test_client


@pytest.fixture(autouse=True)
def clean_db(mongo_db, client):
    for name in mongo_db.list_collection_names():
        mongo_db[name].delete_many({})
    yield


@pytest.fixture
def admin_h(client, mongo_db):
    from tests.helpers import headers_for

    return headers_for(client, mongo_db, "admin")


@pytest.fixture
def ops_h(client, mongo_db):
    from tests.helpers import headers_for

    return headers_for(client, mongo_db, "ops_manager")


@pytest.fixture
def employee_h(client, mongo_db):
    from tests.helpers import headers_for

    return headers_for(client, mongo_db, "employee")


@pytest.fixture
def viewer_h(client, mongo_db):
    from tests.helpers import headers_for

    return headers_for(client, mongo_db, "viewer")
