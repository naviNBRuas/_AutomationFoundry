"""
Comprehensive tests for human-in-the-loop gate management.
"""
import pytest
import time
from human_in_the_loop_gates import (
    GateManager,
    GateRequest,
    GateStatus,
    GateAction,
    GateNotFoundError,
    GateValidationError,
    GateAuthorizationError,
)


class TestGateRequest:
    """Test GateRequest creation and validation."""
    
    def test_basic_gate_creation(self):
        """Test creating a basic gate."""
        gate = GateRequest(
            gate_id="test-gate-1",
            subject="Deploy to production",
            required_approvers=2,
        )
        
        assert gate.gate_id == "test-gate-1"
        assert gate.subject == "Deploy to production"
        assert gate.required_approvers == 2
        assert gate.status == GateStatus.PENDING
        assert len(gate.approvals) == 0
        assert len(gate.rejections) == 0
    
    def test_gate_with_timeout(self):
        """Test gate with timeout."""
        gate = GateRequest(
            gate_id="timeout-gate",
            subject="Test",
            timeout_seconds=1.0,
        )
        
        assert gate.timeout_seconds == 1.0
        assert gate.expires_at is not None
        assert not gate.is_expired()
        
        # Wait for expiration
        time.sleep(1.1)
        assert gate.is_expired()
    
    def test_gate_time_remaining(self):
        """Test time remaining calculation."""
        gate = GateRequest(
            gate_id="test",
            subject="Test",
            timeout_seconds=10.0,
        )
        
        remaining = gate.time_remaining()
        assert remaining is not None
        assert 9.0 <= remaining <= 10.0
    
    def test_gate_authorization(self):
        """Test gate authorization checks."""
        # No restrictions
        gate1 = GateRequest(
            gate_id="open-gate",
            subject="Test",
        )
        assert gate1.is_authorized("anyone")
        
        # With allowed approvers
        gate2 = GateRequest(
            gate_id="restricted-gate",
            subject="Test",
            allowed_approvers={"alice", "bob"},
        )
        assert gate2.is_authorized("alice")
        assert gate2.is_authorized("bob")
        assert not gate2.is_authorized("charlie")
    
    def test_gate_validation_errors(self):
        """Test gate validation on invalid configuration."""
        with pytest.raises(GateValidationError):
            GateRequest(
                gate_id="invalid",
                subject="Test",
                required_approvers=0,  # Must be >= 1
            )
        
        with pytest.raises(GateValidationError):
            GateRequest(
                gate_id="invalid",
                subject="Test",
                required_deniers=0,  # Must be >= 1
            )
        
        with pytest.raises(GateValidationError):
            GateRequest(
                gate_id="invalid",
                subject="Test",
                timeout_seconds=-1.0,  # Must be >= 0
            )
    
    def test_gate_to_dict(self):
        """Test gate serialization to dict."""
        gate = GateRequest(
            gate_id="test",
            subject="Test Gate",
            required_approvers=2,
            metadata={"env": "production"},
        )
        
        data = gate.to_dict()
        
        assert data["gate_id"] == "test"
        assert data["subject"] == "Test Gate"
        assert data["required_approvers"] == 2
        assert data["status"] == "pending"
        assert data["metadata"]["env"] == "production"
        assert isinstance(data["history"], list)

    def test_gate_serialization_roundtrip(self):
        """Test full serialization roundtrip."""
        gate = GateRequest(
            gate_id="roundtrip",
            subject="Test",
            required_approvers=2,
            allowed_approvers={"alice", "bob"},
            metadata={"priority": "high"},
        )
        
        # Add some history
        gate.history.append(GateAction(actor="alice", action="approve"))
        gate.approvals.add("alice")
        
        data = gate.to_dict()
        reconstructed = GateRequest.from_dict(data)
        
        assert reconstructed.gate_id == gate.gate_id
        assert reconstructed.subject == gate.subject
        assert reconstructed.required_approvers == gate.required_approvers
        assert reconstructed.allowed_approvers == gate.allowed_approvers
        assert reconstructed.metadata == gate.metadata
        assert reconstructed.approvals == gate.approvals
        assert len(reconstructed.history) == len(gate.history)
        assert reconstructed.history[0].action == "create"
        assert reconstructed.history[1].action == "approve"
        assert reconstructed.history[1].actor == "alice"


class TestGateManager:
    """Test GateManager functionality."""
    
    def test_manager_creation(self):
        """Test basic manager creation."""
        manager = GateManager()
        assert manager.enable_metrics is True
    
    def test_create_gate(self):
        """Test creating a gate."""
        manager = GateManager()
        
        gate = GateRequest(
            gate_id="gate-1",
            subject="Test",
        )
        
        created = manager.create(gate)
        assert created.gate_id == "gate-1"
        
        # Verify metrics
        metrics = manager.get_metrics()
        assert metrics["gates_created"] == 1
    
    def test_create_simple_gate(self):
        """Test creating gate with convenience method."""
        manager = GateManager()
        
        gate = manager.create_simple(
            subject="Deploy app",
            required_approvers=2,
            timeout_seconds=300.0,
        )
        
        assert gate.subject == "Deploy app"
        assert gate.required_approvers == 2
        assert gate.timeout_seconds == 300.0
        assert gate.gate_id.startswith("gate-")
    
    def test_duplicate_gate_error(self):
        """Test that creating duplicate gate raises error."""
        manager = GateManager()
        
        gate = GateRequest(gate_id="dup", subject="Test")
        manager.create(gate)
        
        with pytest.raises(GateValidationError):
            manager.create(GateRequest(gate_id="dup", subject="Test2"))
    
    def test_approve_gate(self):
        """Test approving a gate."""
        manager = GateManager()
        
        gate = manager.create_simple(
            gate_id="app-1",
            subject="Test",
            required_approvers=2,
        )
        
        # First approval
        updated = manager.approve("app-1", "alice")
        assert "alice" in updated.approvals
        assert updated.status == GateStatus.PENDING
        
        # Second approval (reaches quorum)
        updated = manager.approve("app-1", "bob")
        assert "bob" in updated.approvals
        assert updated.status == GateStatus.APPROVED
        
        # Verify metrics
        metrics = manager.get_metrics()
        assert metrics["gates_approved"] == 1
    
    def test_deny_gate(self):
        """Test denying a gate."""
        manager = GateManager()
        
        gate = manager.create_simple(
            gate_id="deny-1",
            subject="Test",
        )
        
        updated = manager.deny("deny-1", "alice", reason="Not ready")
        
        assert "alice" in updated.rejections
        assert updated.status == GateStatus.DENIED
        assert updated.history[-1].reason == "Not ready"
        
        # Verify metrics
        metrics = manager.get_metrics()
        assert metrics["gates_denied"] == 1
    
    def test_cancel_gate(self):
        """Test cancelling a gate."""
        manager = GateManager()
        
        gate = manager.create_simple(
            gate_id="cancel-1",
            subject="Test",
        )
        
        updated = manager.cancel("cancel-1", "admin", reason="No longer needed")
        
        assert updated.status == GateStatus.CANCELLED
        assert updated.history[-1].action == "cancel"
        
        # Verify metrics
        metrics = manager.get_metrics()
        assert metrics["gates_cancelled"] == 1
    
    def test_gate_expiration(self):
        """Test automatic gate expiration."""
        manager = GateManager()
        
        gate = manager.create_simple(
            gate_id="expire-1",
            subject="Test",
            timeout_seconds=0.5,
        )
        
        # Gate should be pending initially
        retrieved = manager.get("expire-1")
        assert retrieved.status == GateStatus.PENDING
        
        # Wait for expiration
        time.sleep(0.6)
        
        # Getting the gate should trigger expiration
        retrieved = manager.get("expire-1")
        assert retrieved.status == GateStatus.EXPIRED
        
        # Verify metrics
        metrics = manager.get_metrics()
        assert metrics["gates_expired"] == 1
    
    def test_authorization_enforcement(self):
        """Test that authorization is enforced."""
        manager = GateManager()
        
        gate = GateRequest(
            gate_id="restricted",
            subject="Test",
            allowed_approvers={"alice", "bob"},
        )
        manager.create(gate)
        
        # Alice can approve
        manager.approve("restricted", "alice")
        
        # Charlie cannot
        with pytest.raises(GateAuthorizationError):
            manager.approve("restricted", "charlie")
    
    def test_cannot_approve_non_pending_gate(self):
        """Test that non-pending gates cannot be approved."""
        manager = GateManager()
        
        gate = manager.create_simple(
            gate_id="already-approved",
            subject="Test",
            required_approvers=1,
        )
        
        # Approve once (reaches quorum)
        manager.approve("already-approved", "alice")
        
        # Try to approve again
        updated = manager.approve("already-approved", "bob")
        
        # Should still only have alice's approval
        assert updated.approvals == {"alice"}
    
    def test_list_pending_gates(self):
        """Test listing pending gates."""
        manager = GateManager()
        
        # Create various gates
        manager.create_simple(gate_id="pending-1", subject="Test 1")
        manager.create_simple(gate_id="pending-2", subject="Test 2")
        
        gate3 = manager.create_simple(gate_id="approved-1", subject="Test 3")
        manager.approve("approved-1", "alice")
        
        pending = manager.list_pending()
        
        assert len(pending) == 2
        assert all(g.status == GateStatus.PENDING for g in pending)
    
    def test_list_by_status(self):
        """Test listing gates by status."""
        manager = GateManager()
        
        manager.create_simple(gate_id="p1", subject="Test")
        manager.create_simple(gate_id="p2", subject="Test")
        
        gate3 = manager.create_simple(gate_id="a1", subject="Test")
        manager.approve("a1", "alice")
        
        gate4 = manager.create_simple(gate_id="d1", subject="Test")
        manager.deny("d1", "bob")
        
        pending = manager.list_by_status(GateStatus.PENDING)
        approved = manager.list_by_status(GateStatus.APPROVED)
        denied = manager.list_by_status(GateStatus.DENIED)
        
        assert len(pending) == 2
        assert len(approved) == 1
        assert len(denied) == 1
    
    def test_gate_not_found_error(self):
        """Test error when gate not found."""
        manager = GateManager()
        
        with pytest.raises(GateNotFoundError):
            manager.get("nonexistent")
        
        with pytest.raises(GateNotFoundError):
            manager.approve("nonexistent", "alice")
        
        with pytest.raises(GateNotFoundError):
            manager.deny("nonexistent", "bob")
    
    def test_delete_gate(self):
        """Test deleting a gate."""
        manager = GateManager()
        
        manager.create_simple(gate_id="to-delete", subject="Test")
        
        # Verify it exists
        gate = manager.get("to-delete")
        assert gate is not None
        
        # Delete it
        manager.delete("to-delete")
        
        # Verify it's gone
        with pytest.raises(GateNotFoundError):
            manager.get("to-delete")
    
    def test_approval_removes_denial(self):
        """Test that approving removes any previous denial."""
        manager = GateManager()
        
        gate = manager.create_simple(
            gate_id="flip-flop",
            subject="Test",
            required_approvers=2,
            required_deniers=2,
        )
        
        # Alice denies
        manager.deny("flip-flop", "alice")
        assert "alice" in gate.rejections
        
        # Alice changes mind and approves
        updated = manager.approve("flip-flop", "alice")
        assert "alice" in updated.approvals
        assert "alice" not in updated.rejections
    
    def test_gate_history_audit_trail(self):
        """Test that gate maintains complete audit trail."""
        manager = GateManager()
        
        gate = manager.create_simple(
            gate_id="audit-test",
            subject="Test",
            required_approvers=2,
        )
        
        # Check creation is recorded
        assert len(gate.history) == 1
        assert gate.history[0].action == "create"
        
        # Approve
        manager.approve("audit-test", "alice", reason="Looks good")
        
        # Approve again
        updated = manager.approve("audit-test", "bob", reason="Approved")
        
        # Check history
        assert len(updated.history) == 3  # create + 2 approvals
        assert updated.history[1].action == "approve"
        assert updated.history[1].actor == "alice"
        assert updated.history[1].reason == "Looks good"
        assert updated.history[2].action == "approve"
        assert updated.history[2].actor == "bob"


class TestGateCallbacks:
    """Test gate manager callbacks."""
    
    def test_approval_callback(self):
        """Test callback on gate approval."""
        callback_called = []
        
        def on_approval(gate: GateRequest):
            callback_called.append(gate.gate_id)
        
        manager = GateManager(on_approval=on_approval)
        
        gate = manager.create_simple(
            gate_id="cb-test",
            subject="Test",
            required_approvers=1,
        )
        
        manager.approve("cb-test", "alice")
        
        assert "cb-test" in callback_called
    
    def test_denial_callback(self):
        """Test callback on gate denial."""
        callback_called = []
        
        def on_denial(gate: GateRequest):
            callback_called.append(gate.gate_id)
        
        manager = GateManager(on_denial=on_denial)
        
        gate = manager.create_simple(gate_id="deny-cb", subject="Test")
        manager.deny("deny-cb", "bob")
        
        assert "deny-cb" in callback_called
    
    def test_expiration_callback(self):
        """Test callback on gate expiration."""
        callback_called = []
        
        def on_expiration(gate: GateRequest):
            callback_called.append(gate.gate_id)
        
        manager = GateManager(on_expiration=on_expiration)
        
        gate = manager.create_simple(
            gate_id="expire-cb",
            subject="Test",
            timeout_seconds=0.1,
        )
        
        time.sleep(0.2)
        
        # Trigger expiration check
        manager.get("expire-cb")
        
        assert "expire-cb" in callback_called


class TestIntegration:
    """Integration tests for gate workflows."""
    
    def test_multi_approver_workflow(self):
        """Test a multi-approver workflow."""
        manager = GateManager()
        
        # Create gate requiring 3 approvals
        gate = manager.create_simple(
            gate_id="multi-approval",
            subject="Deploy critical service to production",
            required_approvers=3,
            allowed_approvers={"alice", "bob", "charlie", "dave"},
        )
        
        # First approval
        updated = manager.approve("multi-approval", "alice")
        assert updated.status == GateStatus.PENDING
        assert len(updated.approvals) == 1
        
        # Second approval
        updated = manager.approve("multi-approval", "bob")
        assert updated.status == GateStatus.PENDING
        assert len(updated.approvals) == 2
        
        # Third approval (reaches quorum)
        updated = manager.approve("multi-approval", "charlie")
        assert updated.status == GateStatus.APPROVED
        assert len(updated.approvals) == 3
    
    def test_mixed_votes_workflow(self):
        """Test workflow with both approvals and denials."""
        manager = GateManager()
        
        gate = manager.create_simple(
            gate_id="mixed",
            subject="Test",
            required_approvers=2,
            required_deniers=2,
        )
        
        # Some approve, some deny
        manager.approve("mixed", "alice")
        manager.deny("mixed", "bob")
        manager.approve("mixed", "charlie")  # Reaches approval quorum
        
        updated = manager.get("mixed")
        assert updated.status == GateStatus.APPROVED
        assert len(updated.approvals) == 2
        assert len(updated.rejections) == 1


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
