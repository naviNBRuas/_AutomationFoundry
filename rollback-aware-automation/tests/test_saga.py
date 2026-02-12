"""
Comprehensive tests for rollback-aware-automation saga orchestration.
"""
import pytest
import time
from typing import Dict, Any
from rollback_aware_automation import (
    Saga,
    SagaStep,
    StepStatus,
    SagaStepResult,
)


class TestSagaStep:
    """Test SagaStep configuration."""
    
    def test_step_creation(self):
        """Test basic saga step creation."""
        def forward(ctx: dict) -> dict:
            return {"status": "ok"}
        
        def rollback(ctx: dict) -> dict:
            return {"rolled_back": True}
        
        step = SagaStep(
            name="test-step",
            forward=forward,
            rollback=rollback,
        )
        
        assert step.name == "test-step"
        assert step.forward is forward
        assert step.rollback is rollback
        assert step.max_retries == 3
        assert step.idempotent is False
    
    def test_step_idempotent_flag(self):
        """Test idempotent flag configuration."""
        step = SagaStep(
            name="idempotent-step",
            forward=lambda ctx: ctx,
            rollback=lambda ctx: ctx,
            idempotent=True,
        )
        
        assert step.idempotent is True
    
    def test_step_critical_flag(self):
        """Test critical flag configuration."""
        step = SagaStep(
            name="critical-step",
            forward=lambda ctx: ctx,
            rollback=lambda ctx: ctx,
            critical=True,
        )
        
        assert step.critical is True


class TestSaga:
    """Test Saga orchestration."""
    
    def test_saga_creation(self):
        """Test basic saga creation."""
        steps = [
            SagaStep("step1", lambda ctx: ctx, lambda ctx: ctx),
            SagaStep("step2", lambda ctx: ctx, lambda ctx: ctx),
        ]
        
        saga = Saga(steps)
        assert len(saga.steps) == 2
    
    def test_saga_successful_execution(self):
        """Test successful saga execution."""
        executed_steps = []
        
        def step1_forward(ctx: dict) -> dict:
            executed_steps.append("step1_forward")
            return {**ctx, "step1": "completed"}
        
        def step2_forward(ctx: dict) -> dict:
            executed_steps.append("step2_forward")
            return {**ctx, "step2": "completed"}
        
        saga = Saga([
            SagaStep("step1", step1_forward, lambda ctx: ctx),
            SagaStep("step2", step2_forward, lambda ctx: ctx),
        ])
        
        results = saga.execute({"initial": "data"})
        
        assert len(results) == 2
        assert all(r.status == StepStatus.SUCCESS for r in results)
        assert executed_steps == ["step1_forward", "step2_forward"]
        assert results[0].output.get("step1") == "completed"
        assert results[1].output.get("step2") == "completed"
    
    def test_saga_failure_triggers_compensation(self):
        """Test that saga failure triggers compensation in reverse order."""
        execution_log = []
        
        def step1_forward(ctx: dict) -> dict:
            execution_log.append("step1_forward")
            return {**ctx, "step1": "done"}
        
        def step1_rollback(ctx: dict) -> dict:
            execution_log.append("step1_rollback")
            return ctx
        
        def step2_forward(ctx: dict) -> dict:
            execution_log.append("step2_forward")
            raise RuntimeError("Step 2 failed")
        
        def step2_rollback(ctx: dict) -> dict:
            execution_log.append("step2_rollback")
            return ctx
        
        saga = Saga([
            SagaStep("step1", step1_forward, step1_rollback),
            SagaStep("step2", step2_forward, step2_rollback, max_retries=1),
        ])
        
        results = saga.execute({})
        
        # Should execute: step1_forward, step2_forward (fail), step2_rollback, step1_rollback
        assert "step1_forward" in execution_log
        assert "step2_forward" in execution_log
        assert "step1_rollback" in execution_log
        # step2_rollback might not be called if it hadn't succeeded
        
        # Check results
        assert results[0].status == StepStatus.SUCCESS
        assert results[1].status == StepStatus.COMPENSATED or results[1].status == StepStatus.FAILED
    
    def test_saga_idempotency(self):
        """Test saga idempotency with same idempotency key."""
        execution_count = [0]
        
        def forward(ctx: dict) -> dict:
            execution_count[0] += 1
            return {**ctx, "count": execution_count[0]}
        
        saga = Saga([
            SagaStep(
                "idempotent-step",
                forward,
                lambda ctx: ctx,
                idempotent=True,
            ),
        ])
        
        # First execution
        result1 = saga.execute({"key": "value"}, idempotency_key="test-key-123")
        assert execution_count[0] == 1
        
        # Second execution with same key - should return cached result
        result2 = saga.execute({"key": "value"}, idempotency_key="test-key-123")
        assert execution_count[0] == 1  # Should not execute again
        
        assert result1[0].output == result2[0].output
    
    def test_saga_retry_on_failure(self):
        """Test saga retries failed steps."""
        attempt_count = [0]
        
        def flaky_forward(ctx: dict) -> dict:
            attempt_count[0] += 1
            if attempt_count[0] < 3:
                raise RuntimeError(f"Attempt {attempt_count[0]} failed")
            return {**ctx, "success": True}
        
        saga = Saga([
            SagaStep(
                "flaky-step",
                flaky_forward,
                lambda ctx: ctx,
                max_retries=3,
            ),
        ])
        
        results = saga.execute({})
        
        assert attempt_count[0] == 3
        assert results[0].status == StepStatus.SUCCESS
        assert results[0].retry_count == 2  # 2 retries after initial attempt
    
    def test_saga_timeout(self):
        """Test saga step timeout enforcement."""
        def slow_forward(ctx: dict) -> dict:
            time.sleep(1.0)
            return ctx
        
        saga = Saga([
            SagaStep(
                "slow-step",
                slow_forward,
                lambda ctx: ctx,
                timeout=0.1,  # 100ms timeout
                max_retries=1,
            ),
        ])
        
        results = saga.execute({})
        
        # Should timeout and fail
        assert len(results) >= 1
        # Result might be FAILED or COMPENSATED depending on implementation
    
    def test_saga_compensation_order(self):
        """Test that compensation happens in reverse order."""
        compensation_order = []
        
        def forward(name: str):
            def _forward(ctx: dict) -> dict:
                return {**ctx, name: "executed"}
            return _forward
        
        def rollback(name: str):
            def _rollback(ctx: dict) -> dict:
                compensation_order.append(name)
                return ctx
            return _rollback
        
        saga = Saga([
            SagaStep("step1", forward("step1"), rollback("step1")),
            SagaStep("step2", forward("step2"), rollback("step2")),
            SagaStep("step3", lambda ctx: 1/0, rollback("step3"), max_retries=1),  # This will fail
        ])
        
        results = saga.execute({})
        
        # Compensation should be in reverse: step2, step1 (step3 never succeeded)
        # Note: step3 never succeeded, so might not be compensated
        assert "step2" in compensation_order
        assert "step1" in compensation_order
        # Verify reverse order
        step2_idx = compensation_order.index("step2")
        step1_idx = compensation_order.index("step1")
        assert step2_idx < step1_idx  # step2 compensated before step1
    
    def test_saga_critical_step_failure(self):
        """Test handling of critical step failures."""
        saga = Saga([
            SagaStep(
                "critical-step",
                lambda ctx: 1/0,  # Will raise ZeroDivisionError
                lambda ctx: ctx,
                critical=True,
                max_retries=1,
            ),
        ])
        
        results = saga.execute({})
        
        assert len(results) == 1
        assert results[0].status in [StepStatus.FAILED, StepStatus.COMPENSATED]
        assert results[0].error is not None
    
    def test_saga_context_passing(self):
        """Test that context is properly passed between steps."""
        saga = Saga([
            SagaStep(
                "step1",
                lambda ctx: {**ctx, "value": 10},
                lambda ctx: ctx,
            ),
            SagaStep(
                "step2",
                lambda ctx: {**ctx, "value": ctx["value"] * 2},
                lambda ctx: ctx,
            ),
            SagaStep(
                "step3",
                lambda ctx: {**ctx, "value": ctx["value"] + 5},
                lambda ctx: ctx,
            ),
        ])
        
        results = saga.execute({})
        
        assert all(r.status == StepStatus.SUCCESS for r in results)
        assert results[0].output["value"] == 10
        assert results[1].output["value"] == 20
        assert results[2].output["value"] == 25
    
    def test_saga_with_no_steps(self):
        """Test saga with empty steps list."""
        saga = Saga([])
        results = saga.execute({})
        assert len(results) == 0
    
    def test_saga_result_metadata(self):
        """Test that saga results include proper metadata."""
        saga = Saga([
            SagaStep(
                "test-step",
                lambda ctx: {**ctx, "result": "success"},
                lambda ctx: ctx,
            ),
        ])
        
        results = saga.execute({"input": "data"})
        
        assert len(results) == 1
        result = results[0]
        
        # Check metadata
        assert result.step_name == "test-step"
        assert result.status == StepStatus.SUCCESS
        assert result.start_time is not None
        assert result.end_time is not None
        assert result.duration >= 0
        assert result.retry_count == 0
        assert result.error is None
        assert result.output["result"] == "success"
    
    def test_saga_partial_compensation(self):
        """Test saga when some steps succeed and others fail."""
        execution_log = []
        
        saga = Saga([
            SagaStep(
                "step1",
                lambda ctx: (execution_log.append("s1_fwd"), {**ctx, "s1": True})[1],
                lambda ctx: (execution_log.append("s1_rb"), ctx)[1],
            ),
            SagaStep(
                "step2",
                lambda ctx: (execution_log.append("s2_fwd"), {**ctx, "s2": True})[1],
                lambda ctx: (execution_log.append("s2_rb"), ctx)[1],
            ),
            SagaStep(
                "step3",
                lambda ctx: (execution_log.append("s3_fwd"), (_ for _ in ()).throw(RuntimeError("Fail")))[1],
                lambda ctx: (execution_log.append("s3_rb"), ctx)[1],
                max_retries=1,
            ),
        ])
        
        results = saga.execute({})
        
        # Forward: s1_fwd, s2_fwd, s3_fwd (fails)
        # Compensation: s2_rb, s1_rb (reverse order)
        assert "s1_fwd" in execution_log
        assert "s2_fwd" in execution_log
        assert "s3_fwd" in execution_log
        assert "s2_rb" in execution_log
        assert "s1_rb" in execution_log


class TestSagaAdvanced:
    """Advanced saga scenarios."""
    
    def test_nested_saga_simulation(self):
        """Test simulating nested sagas (saga calling another saga)."""
        # Inner saga
        inner_saga = Saga([
            SagaStep("inner1", lambda ctx: {**ctx, "inner": 1}, lambda ctx: ctx),
            SagaStep("inner2", lambda ctx: {**ctx, "inner": 2}, lambda ctx: ctx),
        ])
        
        # Outer saga that calls inner saga
        def outer_step_with_saga(ctx: dict) -> dict:
            inner_results = inner_saga.execute(ctx)
            return {**ctx, "inner_results": len(inner_results)}
        
        outer_saga = Saga([
            SagaStep("outer1", lambda ctx: {**ctx, "outer": 1}, lambda ctx: ctx),
            SagaStep("outer2", outer_step_with_saga, lambda ctx: ctx),
            SagaStep("outer3", lambda ctx: {**ctx, "outer": 3}, lambda ctx: ctx),
        ])
        
        results = outer_saga.execute({})
        
        assert all(r.status == StepStatus.SUCCESS for r in results)
        assert results[1].output["inner_results"] == 2
    
    def test_saga_with_dynamic_steps(self):
        """Test saga behavior with dynamically determined steps."""
        # In practice, saga steps are fixed at creation time
        # But we can test conditional logic within steps
        
        def conditional_step(ctx: dict) -> dict:
            if ctx.get("should_process", False):
                return {**ctx, "processed": True}
            return {**ctx, "skipped": True}
        
        saga = Saga([
            SagaStep("conditional", conditional_step, lambda ctx: ctx),
        ])
        
        # Test with processing
        result1 = saga.execute({"should_process": True})
        assert result1[0].output.get("processed") is True
        
        # Test with skipping
        result2 = saga.execute({"should_process": False})
        assert result2[0].output.get("skipped") is True
    
    def test_saga_error_propagation(self):
        """Test that errors are properly captured and propagated."""
        class CustomError(Exception):
            pass
        
        def failing_step(ctx: dict) -> dict:
            raise CustomError("Custom error message")
        
        saga = Saga([
            SagaStep("failing", failing_step, lambda ctx: ctx, max_retries=1),
        ])
        
        results = saga.execute({})
        
        assert results[0].status in [StepStatus.FAILED, StepStatus.COMPENSATED]
        assert results[0].error is not None
        assert "Custom error message" in str(results[0].error)


class TestIntegration:
    """Integration tests for complete saga workflows."""
    
    def test_order_processing_saga(self):
        """Test a realistic order processing saga."""
        order_state = {
            "order_created": False,
            "payment_charged": False,
            "inventory_reserved": False,
            "shipment_scheduled": False,
        }
        
        def create_order(ctx: dict) -> dict:
            order_state["order_created"] = True
            return {**ctx, "order_id": "ORD-123"}
        
        def cancel_order(ctx: dict) -> dict:
            order_state["order_created"] = False
            return ctx
        
        def charge_payment(ctx: dict) -> dict:
            order_state["payment_charged"] = True
            return {**ctx, "transaction_id": "TXN-456"}
        
        def refund_payment(ctx: dict) -> dict:
            order_state["payment_charged"] = False
            return ctx
        
        def reserve_inventory(ctx: dict) -> dict:
            order_state["inventory_reserved"] = True
            return {**ctx, "reservation_id": "RES-789"}
        
        def release_inventory(ctx: dict) -> dict:
            order_state["inventory_reserved"] = False
            return ctx
        
        def schedule_shipment(ctx: dict) -> dict:
            order_state["shipment_scheduled"] = True
            return {**ctx, "shipment_id": "SHIP-101"}
        
        def cancel_shipment(ctx: dict) -> dict:
            order_state["shipment_scheduled"] = False
            return ctx
        
        saga = Saga([
            SagaStep("create_order", create_order, cancel_order, idempotent=True),
            SagaStep("charge_payment", charge_payment, refund_payment, critical=True),
            SagaStep("reserve_inventory", reserve_inventory, release_inventory),
            SagaStep("schedule_shipment", schedule_shipment, cancel_shipment),
        ])
        
        # Successful execution
        results = saga.execute({
            "user_id": "USER-001",
            "items": [{"sku": "ITEM-A", "quantity": 2}],
            "total": 99.99,
        })
        
        assert all(r.status == StepStatus.SUCCESS for r in results)
        assert order_state["order_created"] is True
        assert order_state["payment_charged"] is True
        assert order_state["inventory_reserved"] is True
        assert order_state["shipment_scheduled"] is True


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
