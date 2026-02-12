
import pytest
from typing import Dict, List, Optional
from human_in_the_loop_gates import (
    GateManager,
    GateRequest,
    GateStorage,
    GateValidationError,
    GateNotFoundError,
)

class MockStorage(GateStorage):
    """Mock storage for testing interaction."""
    def __init__(self):
        self.gates = {}
        self.calls = []

    def create(self, gate: GateRequest) -> None:
        self.calls.append(("create", gate.gate_id))
        self.gates[gate.gate_id] = gate

    def get(self, gate_id: str) -> Optional[GateRequest]:
        self.calls.append(("get", gate_id))
        return self.gates.get(gate_id)

    def update(self, gate: GateRequest) -> None:
        self.calls.append(("update", gate.gate_id))
        self.gates[gate.gate_id] = gate

    def delete(self, gate_id: str) -> None:
        self.calls.append(("delete", gate_id))
        if gate_id in self.gates:
            del self.gates[gate_id]

    def list_all(self) -> List[GateRequest]:
        self.calls.append(("list_all",))
        return list(self.gates.values())

class TestStorageIntegration:
    def test_custom_storage_usage(self):
        """Test that GateManager uses the provided storage backend."""
        storage = MockStorage()
        manager = GateManager(storage=storage)
        
        # Test Create
        gate = manager.create_simple(gate_id="test-1", subject="Test")
        assert ("create", "test-1") in storage.calls
        assert "test-1" in storage.gates
        
        # Test Get
        fetched = manager.get("test-1")
        assert ("get", "test-1") in storage.calls
        assert fetched.gate_id == "test-1"
        
        # Test Update (Approve)
        manager.approve("test-1", "alice")
        assert ("update", "test-1") in storage.calls
        assert "alice" in storage.gates["test-1"].approvals
        
        # Test Delete
        manager.delete("test-1")
        assert ("delete", "test-1") in storage.calls
        assert "test-1" not in storage.gates

    def test_storage_concurrency_isolation(self):
        """
        Verify that two managers with different storages are isolated.
        """
        s1 = MockStorage()
        s2 = MockStorage()
        
        m1 = GateManager(storage=s1)
        m2 = GateManager(storage=s2)
        
        m1.create_simple(gate_id="g1", subject="Subject 1")
        m2.create_simple(gate_id="g1", subject="Subject 2 (same ID diff storage)")
        
        assert s1.gates["g1"].subject == "Subject 1"
        assert s2.gates["g1"].subject == "Subject 2 (same ID diff storage)"
