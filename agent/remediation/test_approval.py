import pytest

from agent.remediation.approval import ApprovalManager
from agent.remediation.executor import RemediationExecutor


def test_new_request_requires_approval():
    manager = ApprovalManager()
    request = manager.propose(
        action="restart_service",
        target="dns",
        reason="DNS service appears unavailable",
    )
    assert request.status == "pending"


def test_request_can_be_approved():
    manager = ApprovalManager()
    request = manager.propose("restart_service", "dns", "Test")
    approved = manager.approve(request.request_id)
    assert approved.status == "approved"


def test_request_can_be_rejected():
    manager = ApprovalManager()
    request = manager.propose("restart_service", "dns", "Test")
    rejected = manager.reject(request.request_id)
    assert rejected.status == "rejected"


def test_cannot_approve_rejected_request():
    manager = ApprovalManager()
    request = manager.propose("restart_service", "dns", "Test")
    manager.reject(request.request_id)

    with pytest.raises(ValueError):
        manager.approve(request.request_id)


def test_unknown_request_is_rejected():
    manager = ApprovalManager()

    with pytest.raises(ValueError):
        manager.approve("unknown-id")


def test_empty_proposal_is_rejected():
    manager = ApprovalManager()

    with pytest.raises(ValueError):
        manager.propose("", "dns", "Test")

def test_pending_request_cannot_execute():
    manager = ApprovalManager()
    request = manager.propose("flush_dns_cache", "localhost", "Test")
    executor = RemediationExecutor(manager)

    with pytest.raises(PermissionError):
        executor.execute(request.request_id)


def test_approved_request_does_not_execute_commands():
    manager = ApprovalManager()
    request = manager.propose("flush_dns_cache", "localhost", "Test")
    manager.approve(request.request_id)

    result = RemediationExecutor(manager).execute(request.request_id)

    assert result["status"] == "approved_not_executed"


def test_unapproved_action_is_rejected():
    manager = ApprovalManager()
    request = manager.propose("restart_service", "dns", "Test")
    manager.approve(request.request_id)

    with pytest.raises(ValueError):
        RemediationExecutor(manager).execute(request.request_id)

def test_approved_request_cannot_be_executed_twice():
    manager = ApprovalManager()
    request = manager.propose("flush_dns_cache", "localhost", "Test")
    manager.approve(request.request_id)
    executor = RemediationExecutor(manager)

    executor.execute(request.request_id)

    with pytest.raises(PermissionError):
        executor.execute(request.request_id)
