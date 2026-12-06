import os

import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.db.base import Base
from app.models import Incident, RemediationRequest


TEST_DATABASE_URL = os.environ.get("TEST_DATABASE_URL")
TEST_API_KEY = "test-remediation-key"

if not TEST_DATABASE_URL:
    raise RuntimeError(
        "Set TEST_DATABASE_URL to the dedicated test database URL."
    )


@pytest_asyncio.fixture
async def client():
    previous_api_key = os.environ.get("REMEDIATION_API_KEY")
    os.environ["REMEDIATION_API_KEY"] = TEST_API_KEY

    engine = create_async_engine(TEST_DATABASE_URL, echo=False)

    session_factory = async_sessionmaker(
        engine,
        expire_on_commit=False,
    )

    try:
        async with engine.begin() as connection:
            await connection.run_sync(Base.metadata.create_all)

        from app.db.session import get_db
        from app.main import app

        async def override_get_db():
            async with session_factory() as session:
                yield session

        app.dependency_overrides[get_db] = override_get_db

        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test",
            headers={"X-API-Key": TEST_API_KEY},
        ) as test_client:
            yield test_client

    finally:
        if "app" in locals():
            app.dependency_overrides.clear()

        async with engine.begin() as connection:
            await connection.run_sync(Base.metadata.drop_all)

        await engine.dispose()

        if previous_api_key is None:
            os.environ.pop("REMEDIATION_API_KEY", None)
        else:
            os.environ["REMEDIATION_API_KEY"] = previous_api_key
