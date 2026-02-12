"""Test suite for workflow engine."""
from __future__ import annotations

import pytest
from workflow_engine import (
    Workflow,
    Task,
    WorkflowEngine,
    ValidationError,
    TaskStatus,
    make_workflow,
)


def test_simple_workflow():
    """Test basic workflow execution."""
    def task_a(_ctx: dict) -> int:
        return 1
    
    def task_b(ctx: dict) -> int:
        return ctx["task_a"] + 1
    
    workflow = make_workflow([
        Task("task_a", task_a),
        Task("task_b", task_b, depends_on=["task_a"]),
    ])
    
    engine = WorkflowEngine(workflow)
    results = engine.run()
    
    assert len(results) == 2
    assert results[0].status == TaskStatus.SUCCESS
    assert results[0].output == 1
    assert results[1].status == TaskStatus.SUCCESS
    assert results[1].output == 2


def test_workflow_with_failure():
    """Test workflow handles failures correctly."""
    def task_fail(_ctx: dict) -> None:
        raise RuntimeError("Task failed")
    
    def task_after(_ctx: dict) -> int:
        return 42
    
    workflow = make_workflow([
        Task("fail", task_fail),
        Task("after", task_after, depends_on=["fail"]),
    ])
    
    engine = WorkflowEngine(workflow)
    results = engine.run()
    
    assert len(results) == 1  # Only failed task executed (fail-fast)
    assert results[0].status == TaskStatus.FAILED
    assert isinstance(results[0].error, RuntimeError)


def test_workflow_with_retry():
    """Test task retry functionality."""
    call_count = {"count": 0}
    
    def task_retry_then_succeed(_ctx: dict) -> str:
        call_count["count"] += 1
        if call_count["count"] < 3:
            raise RuntimeError(f"Attempt {call_count['count']} failed")
        return "success"
    
    workflow = make_workflow([
        Task("retry_task", task_retry_then_succeed, max_retries=3, retry_delay=0.01),
    ])
    
    engine = WorkflowEngine(workflow)
    results = engine.run()
    
    assert len(results) == 1
    assert results[0].status == TaskStatus.SUCCESS
    assert results[0].output == "success"
    assert results[0].retry_count == 2  # Failed twice, succeeded on third


def test_circular_dependency_detection():
    """Test that circular dependencies are detected."""
    with pytest.raises(ValidationError, match="Circular dependency"):
        make_workflow([
            Task("a", lambda ctx: 1, depends_on=["b"]),
            Task("b", lambda ctx: 2, depends_on=["a"]),
        ])


def test_missing_dependency():
    """Test that missing dependencies are caught."""
    with pytest.raises(ValidationError, match="unknown task"):
        make_workflow([
            Task("a", lambda ctx: 1, depends_on=["nonexistent"]),
        ])


def test_empty_workflow():
    """Test that empty workflows are rejected."""
    with pytest.raises(ValidationError, match="at least one task"):
        Workflow(tasks={})


def test_topological_ordering():
    """Test that tasks are executed in correct order."""
    execution_order = []
    
    def make_tracker(name: str):
        def track(_ctx: dict) -> str:
            execution_order.append(name)
            return name
        return track
    
    workflow = make_workflow([
        Task("c", make_tracker("c"), depends_on=["a", "b"]),
        Task("b", make_tracker("b"), depends_on=["a"]),
        Task("a", make_tracker("a")),
    ])
    
    engine = WorkflowEngine(workflow)
    engine.run()
    
    assert execution_order == ["a", "b", "c"]


def test_parallel_ready_tasks():
    """Test that independent tasks can be ready simultaneously."""
    workflow = make_workflow([
        Task("a", lambda ctx: 1),
        Task("b", lambda ctx: 2),
        Task("c", lambda ctx: 3, depends_on=["a", "b"]),
    ])
    
    engine = WorkflowEngine(workflow)
    results = engine.run()
    
    assert len(results) == 3
    # a and b should execute before c
    assert results[2].task_id == "c"
    assert results[2].output == 3


def test_context_passing():
    """Test that context is correctly passed between tasks."""
    workflow = make_workflow([
        Task("input", lambda ctx: {"value": 10}),
        Task("double", lambda ctx: ctx["input"]["value"] * 2, depends_on=["input"]),
        Task("add_five", lambda ctx: ctx["double"] + 5, depends_on=["double"]),
    ])
    
    engine = WorkflowEngine(workflow)
    results = engine.run()
    
    assert results[-1].output == 25  # (10 * 2) + 5


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
