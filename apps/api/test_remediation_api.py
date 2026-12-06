
import asyncio
from unittest.mock import AsyncMock, patch

import pytest


@pytest.mark.asyncio
async def test_remediation_endpoints_exist(client):
    response = await client.get("/openapi.json")

    assert response.status_code == 200
    paths = response.json()["paths"]
    assert "/remediation/proposals" in paths
    assert "/remediation/proposals/{request_id}/approve" in paths
    assert "/remediation/proposals/{request_id}/reject" in paths
    assert "/remediation/proposals/{request_id}" in paths
    assert "/remediation/proposals/{request_id}/execute" in paths


@pytest.mark.asyncio
async def test_create_proposal_rejects_invalid_payload(client):
    response = await client.post(
        "/remediation/proposals",
        json={
            "action": "",
            "target": "localhost",
            "reason": "Validation test",
        },
    )
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_create_proposal_rejects_unknown_action(client):
    response = await client.post(
        "/remediation/proposals",
        json={
            "action": "delete_files",
            "target": "example.com",
            "reason": "Must be rejected",
        },
    )
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_create_proposal_rejects_ip_as_dns_target(client):
    response = await client.post(
        "/remediation/proposals",
        json={
            "action": "dns_lookup",
            "target": "192.0.2.10",
            "reason": "Must use a hostname",
        },
    )
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_unknown_proposal_returns_not_found(client):
    response = await client.get(
        "/remediation/proposals/"
        "00000000-0000-4000-8000-000000000000"
    )
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_execute_pending_proposal_is_forbidden(client):
    created = await client.post(
        "/remediation/proposals",
        json={
            "action": "flush_dns_cache",
            "target": "localhost",
            "reason": "Pending execution safety test",
        },
    )
    assert created.status_code == 201

    request_id = created.json()["request_id"]
    response = await client.post(
        f"/remediation/proposals/{request_id}/execute"
    )

    assert response.status_code == 403
    assert response.json()["detail"] == (
        "Remediation requires explicit approval."
    )


@pytest.mark.asyncio
async def test_execute_unknown_proposal_returns_not_found(client):
    response = await client.post(
        "/remediation/proposals/"
        "00000000-0000-4000-8000-000000000000/execute"
    )
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_remediation_approval_lifecycle(client):
    from unittest.mock import AsyncMock, patch

    created = await client.post(
        "/remediation/proposals",
        json={
            "action": "dns_lookup",
            "target": "example.com",
            "reason": "Automated lifecycle safety test",
        },
    )

    assert created.status_code == 201
    request_id = created.json()["request_id"]
    assert created.json()["status"] == "pending"

    pending = await client.post(
        f"/remediation/proposals/{request_id}/execute"
    )
    assert pending.status_code == 403

    approved = await client.post(
        f"/remediation/proposals/{request_id}/approve"
    )
    assert approved.status_code == 200
    assert approved.json()["status"] == "approved"

    fake_result = {
        "status": "completed",
        "action": "dns_lookup",
        "target": "example.com",
        "addresses": ["192.0.2.10"],
        "message": "Read-only DNS lookup completed; no system changes were made.",
    }

    with patch(
        "agent.remediation.handlers.RemediationHandler.execute",
        new_callable=AsyncMock,
        return_value=fake_result,
    ):
        executed = await client.post(
            f"/remediation/proposals/{request_id}/execute"
        )

    assert executed.status_code == 200
    assert executed.json()["status"] == "completed"
    assert executed.json()["approval_status"] == "consumed"

    repeated = await client.post(
        f"/remediation/proposals/{request_id}/execute"
    )
    assert repeated.status_code == 403

@pytest.mark.asyncio
async def test_dns_lookup_requires_approval_and_consumes_request(client):
    created = await client.post(
        "/remediation/proposals",
        json={
            "action": "dns_lookup",
            "target": "example.com",
            "reason": "Investigate a DNS resolution issue",
        },
    )
    assert created.status_code == 201

    request_id = created.json()["request_id"]

    pending = await client.post(
        f"/remediation/proposals/{request_id}/execute"
    )
    assert pending.status_code == 403

    approved = await client.post(
        f"/remediation/proposals/{request_id}/approve"
    )
    assert approved.status_code == 200

    fake_result = {
        "status": "completed",
        "action": "dns_lookup",
        "target": "example.com",
        "addresses": ["192.0.2.10"],
        "message": (
            "Read-only DNS lookup completed; no system changes were made."
        ),
    }

    with patch(
        "agent.remediation.handlers.RemediationHandler.execute",
        new_callable=AsyncMock,
        return_value=fake_result,
    ):
        response = await client.post(
            f"/remediation/proposals/{request_id}/execute"
        )

    assert response.status_code == 200
    assert response.json()["status"] == "completed"
    assert response.json()["approval_status"] == "consumed"

    repeated = await client.post(
        f"/remediation/proposals/{request_id}/execute"
    )
    assert repeated.status_code == 403


@pytest.mark.asyncio
async def test_concurrent_approval_attempts_only_allow_one_transition(client):
    created = await client.post(
        "/remediation/proposals",
        json={
            "action": "dns_lookup",
            "target": "example.com",
            "reason": "Concurrent approval safety test",
        },
    )
    assert created.status_code == 201

    request_id = created.json()["request_id"]

    async def approve():
        return await client.post(
            f"/remediation/proposals/{request_id}/approve"
        )

    first, second = await asyncio.gather(approve(), approve())

    assert sorted([first.status_code, second.status_code]) == [200, 409]


@pytest.mark.asyncio
async def test_concurrent_execution_consumes_approval_once(client):
    created = await client.post(
        "/remediation/proposals",
        json={
            "action": "dns_lookup",
            "target": "example.com",
            "reason": "Concurrent execution safety test",
        },
    )
    assert created.status_code == 201

    request_id = created.json()["request_id"]

    approved = await client.post(
        f"/remediation/proposals/{request_id}/approve"
    )
    assert approved.status_code == 200

    fake_result = {
        "status": "completed",
        "action": "dns_lookup",
        "target": "example.com",
        "addresses": ["192.0.2.10"],
        "message": (
            "Read-only DNS lookup completed; no system changes were made."
        ),
    }

    with patch(
        "agent.remediation.handlers.RemediationHandler.execute",
        new_callable=AsyncMock,
        return_value=fake_result,
    ):
        first, second = await asyncio.gather(
            client.post(
                f"/remediation/proposals/{request_id}/execute"
            ),
            client.post(
                f"/remediation/proposals/{request_id}/execute"
            ),
        )

    statuses = sorted([first.status_code, second.status_code])
    assert statuses == [200, 403]

@pytest.mark.asyncio
async def test_failed_dns_lookup_preserves_approval(client):
    created = await client.post(
        "/remediation/proposals",
        json={
            "action": "dns_lookup",
            "target": "example.com",
            "reason": "DNS failure safety test",
        },
    )
    assert created.status_code == 201
    request_id = created.json()["request_id"]

    approved = await client.post(
        f"/remediation/proposals/{request_id}/approve"
    )
    assert approved.status_code == 200

    with patch(
        "agent.remediation.handlers.RemediationHandler.execute",
        new_callable=AsyncMock,
        side_effect=RuntimeError("DNS lookup failed."),
    ):
        response = await client.post(
            f"/remediation/proposals/{request_id}/execute"
        )

    assert response.status_code == 502

    proposal = await client.get(
        f"/remediation/proposals/{request_id}"
    )
    assert proposal.status_code == 200
    assert proposal.json()["status"] == "approved"
@pytest.mark.asyncio
async def test_concurrent_execution_uses_independent_sessions(client):
    import asyncio
    import os
    from unittest.mock import AsyncMock

    from sqlalchemy import select
    from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

    from agent.remediation.executor import DatabaseRemediationExecutor
    from app.models import RemediationRequest

    created = await client.post(
        "/remediation/proposals",
        json={
            "action": "dns_lookup",
            "target": "example.com",
            "reason": "Independent session concurrency test",
        },
    )
    assert created.status_code == 201
    request_id = created.json()["request_id"]

    approved = await client.post(
        f"/remediation/proposals/{request_id}/approve"
    )
    assert approved.status_code == 200

    engine = create_async_engine(
        os.environ["TEST_DATABASE_URL"],
        echo=False,
    )
    session_factory = async_sessionmaker(
        engine,
        expire_on_commit=False,
    )

    async def execute_once():
        async with session_factory() as session:
            executor = DatabaseRemediationExecutor()
            executor.handler.execute = AsyncMock(
                return_value={
                    "status": "completed",
                    "action": "dns_lookup",
                    "target": "example.com",
                    "addresses": ["192.0.2.10"],
                    "message": "Mock DNS lookup completed.",
                }
            )

            try:
                result = await executor.execute(session, request_id)
                return result["status"]
            except PermissionError:
                return "forbidden"

    try:
        results = await asyncio.gather(
            execute_once(),
            execute_once(),
        )

        assert results.count("completed") == 1
        assert results.count("forbidden") == 1

        async with session_factory() as session:
            result = await session.execute(
                select(RemediationRequest).where(
                    RemediationRequest.request_id == request_id
                )
            )
            proposal = result.scalar_one()
            assert proposal.status == "consumed"
    finally:
        await engine.dispose()
@pytest.mark.asyncio
async def test_cache_flush_failure_preserves_approval(client):
    from unittest.mock import patch

    created = await client.post(
        "/remediation/proposals",
        json={
            "action": "flush_dns_cache",
            "target": "localhost",
            "reason": "Cache flush failure safety test",
        },
    )
    assert created.status_code == 201
    request_id = created.json()["request_id"]

    approved = await client.post(
        f"/remediation/proposals/{request_id}/approve"
    )
    assert approved.status_code == 200

    with patch(
        "agent.remediation.handlers.shutil.which",
        return_value=None,
    ):
        response = await client.post(
            f"/remediation/proposals/{request_id}/execute"
        )

    assert response.status_code == 502

    proposal = await client.get(
        f"/remediation/proposals/{request_id}"
    )
    assert proposal.status_code == 200
    assert proposal.json()["status"] == "approved"


@pytest.mark.asyncio
async def test_cache_flush_success_consumes_approval_once(client):
    created = await client.post(
        "/remediation/proposals",
        json={
            "action": "flush_dns_cache",
            "target": "localhost",
            "reason": "Cache flush success lifecycle test",
        },
    )
    assert created.status_code == 201
    request_id = created.json()["request_id"]

    approved = await client.post(
        f"/remediation/proposals/{request_id}/approve"
    )
    assert approved.status_code == 200
    assert approved.json()["status"] == "approved"

    fake_result = {
        "status": "completed",
        "action": "flush_dns_cache",
        "message": "DNS cache flushed successfully.",
    }

    with patch(
        "agent.remediation.handlers.RemediationHandler.execute",
        new_callable=AsyncMock,
        return_value=fake_result,
    ) as mocked_execute:
        executed = await client.post(
            f"/remediation/proposals/{request_id}/execute"
        )

        assert executed.status_code == 200
        assert executed.json()["status"] == "completed"
        assert executed.json()["approval_status"] == "consumed"

        mocked_execute.assert_awaited_once_with(
            action="flush_dns_cache",
            target="localhost",
        )

        repeated = await client.post(
            f"/remediation/proposals/{request_id}/execute"
        )
        assert repeated.status_code == 403

        # The handler must not run a second time.
        mocked_execute.assert_awaited_once()


@pytest.mark.asyncio
async def test_remediation_rejects_missing_api_key(client):
    response = await client.get(
        "/remediation/proposals/"
        "00000000-0000-4000-8000-000000000000",
        headers={"X-API-Key": ""},
    )
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_remediation_rejects_invalid_api_key(client):
    response = await client.get(
        "/remediation/proposals/"
        "00000000-0000-4000-8000-000000000000",
        headers={"X-API-Key": "wrong-secret"},
    )
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_remediation_accepts_valid_api_key(client):
    response = await client.get(
        "/remediation/proposals/"
        "00000000-0000-4000-8000-000000000000"
    )
    assert response.status_code == 404
