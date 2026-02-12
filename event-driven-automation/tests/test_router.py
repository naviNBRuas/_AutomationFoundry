"""
Comprehensive tests for event-driven-automation router.
"""
import pytest
import time
from typing import Dict, Any
from event_driven_automation import (
    EventRouter,
    Event,
    Route,
    EventPriority,
    RouteResult,
)


class TestEvent:
    """Test Event creation and validation."""
    
    def test_event_creation(self):
        """Test basic event creation."""
        event = Event(
            id="test-1",
            type="user.created",
            source="auth-service",
            payload={"user_id": "123", "email": "test@example.com"},
        )
        
        assert event.id == "test-1"
        assert event.type == "user.created"
        assert event.source == "auth-service"
        assert event.payload["user_id"] == "123"
        assert event.timestamp is not None
        assert event.correlation_id is not None
    
    def test_event_auto_generates_id(self):
        """Test that Event auto-generates UUID if not provided."""
        event = Event(type="test.event", source="test")
        assert event.id is not None
        assert len(event.id) > 0
    
    def test_event_auto_generates_timestamp(self):
        """Test that Event auto-generates timestamp."""
        event = Event(type="test.event", source="test")
        assert event.timestamp is not None
        assert event.timestamp <= time.time()
    
    def test_event_metadata(self):
        """Test event metadata handling."""
        metadata = {"region": "us-west-2", "environment": "production"}
        event = Event(
            type="test.event",
            source="test",
            metadata=metadata,
        )
        assert event.metadata == metadata


class TestRoute:
    """Test Route configuration and matching."""
    
    def test_route_creation(self):
        """Test basic route creation."""
        def handler(event: Event) -> Dict[str, Any]:
            return {"status": "ok"}
        
        route = Route(
            name="test-route",
            predicate=lambda e: e.type == "test.event",
            handler=handler,
        )
        
        assert route.name == "test-route"
        assert route.enabled is True
        assert route.priority == EventPriority.NORMAL
        assert route.max_retries == 3
    
    def test_route_priority(self):
        """Test route priority settings."""
        route_high = Route(
            name="high-priority",
            predicate=lambda e: True,
            handler=lambda e: {},
            priority=EventPriority.HIGH,
        )
        
        route_low = Route(
            name="low-priority",
            predicate=lambda e: True,
            handler=lambda e: {},
            priority=EventPriority.LOW,
        )
        
        assert route_high.priority > route_low.priority
    
    def test_route_matching(self):
        """Test route predicate matching."""
        route = Route(
            name="user-events",
            predicate=lambda e: e.type.startswith("user."),
            handler=lambda e: {"matched": True},
        )
        
        event_match = Event(type="user.created", source="test")
        event_no_match = Event(type="order.created", source="test")
        
        assert route.predicate(event_match) is True
        assert route.predicate(event_no_match) is False


class TestEventRouter:
    """Test EventRouter functionality."""
    
    def test_router_creation(self):
        """Test basic router creation."""
        router = EventRouter(enable_metrics=True)
        assert router.enable_metrics is True
    
    def test_add_route(self):
        """Test adding routes to router."""
        router = EventRouter()
        
        def handler(event: Event) -> Dict[str, Any]:
            return {"handled": True}
        
        route = Route(
            name="test-route",
            predicate=lambda e: e.type == "test.event",
            handler=handler,
        )
        
        router.add_route(route)
        # Router should accept the route
        assert True
    
    def test_dispatch_single_route(self):
        """Test dispatching event to single matching route."""
        router = EventRouter()
        
        handled = []
        
        def handler(event: Event) -> Dict[str, Any]:
            handled.append(event.id)
            return {"status": "processed", "event_id": event.id}
        
        router.add_route(Route(
            name="test-handler",
            predicate=lambda e: e.type == "test.event",
            handler=handler,
        ))
        
        event = Event(type="test.event", source="test")
        results = router.dispatch(event)
        
        assert len(results) == 1
        assert results[0].success is True
        assert results[0].route_name == "test-handler"
        assert event.id in handled
    
    def test_dispatch_multiple_routes(self):
        """Test dispatching event to multiple matching routes."""
        router = EventRouter()
        
        results_tracker = []
        
        def handler1(event: Event) -> Dict[str, Any]:
            results_tracker.append("handler1")
            return {"handler": "1"}
        
        def handler2(event: Event) -> Dict[str, Any]:
            results_tracker.append("handler2")
            return {"handler": "2"}
        
        router.add_route(Route(
            name="route1",
            predicate=lambda e: e.type.startswith("test."),
            handler=handler1,
        ))
        
        router.add_route(Route(
            name="route2",
            predicate=lambda e: e.type.startswith("test."),
            handler=handler2,
        ))
        
        event = Event(type="test.event", source="test")
        results = router.dispatch(event)
        
        assert len(results) == 2
        assert all(r.success for r in results)
        assert "handler1" in results_tracker
        assert "handler2" in results_tracker
    
    def test_dispatch_no_matching_routes(self):
        """Test dispatching event with no matching routes."""
        router = EventRouter()
        
        router.add_route(Route(
            name="user-handler",
            predicate=lambda e: e.type.startswith("user."),
            handler=lambda e: {},
        ))
        
        event = Event(type="order.created", source="test")
        results = router.dispatch(event)
        
        assert len(results) == 0
    
    def test_dispatch_priority_ordering(self):
        """Test that routes are executed in priority order."""
        router = EventRouter()
        
        execution_order = []
        
        def high_handler(event: Event) -> Dict[str, Any]:
            execution_order.append("high")
            return {}
        
        def normal_handler(event: Event) -> Dict[str, Any]:
            execution_order.append("normal")
            return {}
        
        def low_handler(event: Event) -> Dict[str, Any]:
            execution_order.append("low")
            return {}
        
        # Add in reverse priority order
        router.add_route(Route(
            name="low",
            predicate=lambda e: True,
            handler=low_handler,
            priority=EventPriority.LOW,
        ))
        
        router.add_route(Route(
            name="high",
            predicate=lambda e: True,
            handler=high_handler,
            priority=EventPriority.HIGH,
        ))
        
        router.add_route(Route(
            name="normal",
            predicate=lambda e: True,
            handler=normal_handler,
            priority=EventPriority.NORMAL,
        ))
        
        event = Event(type="test.event", source="test")
        router.dispatch(event)
        
        # Should execute in priority order: high, normal, low
        assert execution_order == ["high", "normal", "low"]
    
    def test_handler_exception_handling(self):
        """Test that handler exceptions are caught and recorded."""
        router = EventRouter()
        
        def failing_handler(event: Event) -> Dict[str, Any]:
            raise ValueError("Intentional failure")
        
        router.add_route(Route(
            name="failing-route",
            predicate=lambda e: True,
            handler=failing_handler,
            max_retries=1,  # Fail faster
        ))
        
        event = Event(type="test.event", source="test")
        results = router.dispatch(event)
        
        assert len(results) == 1
        assert results[0].success is False
        assert "Intentional failure" in str(results[0].error)
    
    def test_retry_on_failure(self):
        """Test that failed handlers are retried."""
        router = EventRouter()
        
        attempt_count = [0]
        
        def flaky_handler(event: Event) -> Dict[str, Any]:
            attempt_count[0] += 1
            if attempt_count[0] < 3:
                raise RuntimeError(f"Attempt {attempt_count[0]} failed")
            return {"success": True, "attempts": attempt_count[0]}
        
        router.add_route(Route(
            name="flaky-route",
            predicate=lambda e: True,
            handler=flaky_handler,
            max_retries=3,
        ))
        
        event = Event(type="test.event", source="test")
        results = router.dispatch(event)
        
        assert len(results) == 1
        assert results[0].success is True
        assert attempt_count[0] == 3
    
    def test_disabled_route_skipped(self):
        """Test that disabled routes are not executed."""
        router = EventRouter()
        
        executed = []
        
        def handler(event: Event) -> Dict[str, Any]:
            executed.append(True)
            return {}
        
        router.add_route(Route(
            name="disabled-route",
            predicate=lambda e: True,
            handler=handler,
            enabled=False,
        ))
        
        event = Event(type="test.event", source="test")
        results = router.dispatch(event)
        
        assert len(results) == 0
        assert len(executed) == 0
    
    def test_metrics_collection(self):
        """Test that metrics are collected when enabled."""
        router = EventRouter(enable_metrics=True)
        
        router.add_route(Route(
            name="test-route",
            predicate=lambda e: True,
            handler=lambda e: {"status": "ok"},
        ))
        
        event1 = Event(type="test.event", source="test")
        event2 = Event(type="test.event", source="test")
        
        router.dispatch(event1)
        router.dispatch(event2)
        
        metrics = router.get_metrics()
        
        assert metrics["events_received"] == 2
        assert metrics["events_dispatched"] == 2
        assert metrics["routes_matched"] == 2
    
    def test_dead_letter_queue(self):
        """Test that failed events go to dead-letter queue."""
        router = EventRouter()
        
        def always_fail(event: Event) -> Dict[str, Any]:
            raise RuntimeError("Always fails")
        
        router.add_route(Route(
            name="failing-route",
            predicate=lambda e: True,
            handler=always_fail,
            max_retries=1,
        ))
        
        event = Event(type="test.event", source="test", payload={"data": "important"})
        results = router.dispatch(event)
        
        assert results[0].success is False
        
        dlq = router.get_dead_letter_queue()
        assert len(dlq) == 1
        assert dlq[0]["event"]["id"] == event.id
        assert dlq[0]["event"]["payload"]["data"] == "important"
        assert "error" in dlq[0]
    
    def test_timeout_enforcement(self):
        """Test that handler timeout is enforced."""
        router = EventRouter()
        
        def slow_handler(event: Event) -> Dict[str, Any]:
            time.sleep(2.0)
            return {"status": "completed"}
        
        router.add_route(Route(
            name="slow-route",
            predicate=lambda e: True,
            handler=slow_handler,
            timeout=0.1,  # 100ms timeout
            max_retries=1,
        ))
        
        event = Event(type="test.event", source="test")
        results = router.dispatch(event)
        
        # Should timeout
        assert len(results) == 1
        assert results[0].success is False
        assert isinstance(results[0].error, TimeoutError)


class TestShutdown:
    """Test router shutdown functionality."""

    def test_shutdown(self):
        """Test that shutdown cleans up resources."""
        router = EventRouter()
        router.shutdown()
        
        # After shutdown, submitting to executor should raise RuntimeError
        with pytest.raises(RuntimeError):
            router._executor.submit(lambda: True)



class TestIntegration:
    """Integration tests for complete workflows."""
    
    def test_event_pipeline(self):
        """Test a complete event processing pipeline."""
        router = EventRouter(enable_metrics=True)
        
        pipeline_results = []
        
        def validate_handler(event: Event) -> Dict[str, Any]:
            pipeline_results.append("validated")
            return {"valid": True}
        
        def process_handler(event: Event) -> Dict[str, Any]:
            pipeline_results.append("processed")
            return {"processed": True}
        
        def audit_handler(event: Event) -> Dict[str, Any]:
            pipeline_results.append("audited")
            return {"audited": True}
        
        # High priority: validation
        router.add_route(Route(
            name="validate",
            predicate=lambda e: e.type == "order.created",
            handler=validate_handler,
            priority=EventPriority.HIGH,
        ))
        
        # Normal priority: processing
        router.add_route(Route(
            name="process",
            predicate=lambda e: e.type == "order.created",
            handler=process_handler,
            priority=EventPriority.NORMAL,
        ))
        
        # Low priority: audit
        router.add_route(Route(
            name="audit",
            predicate=lambda e: e.type == "order.created",
            handler=audit_handler,
            priority=EventPriority.LOW,
        ))
        
        event = Event(
            type="order.created",
            source="order-service",
            payload={"order_id": "ORD-123", "amount": 99.99},
        )
        
        results = router.dispatch(event)
        
        assert len(results) == 3
        assert all(r.success for r in results)
        assert pipeline_results == ["validated", "processed", "audited"]
        
        metrics = router.get_metrics()
        assert metrics["events_received"] == 1
        assert metrics["routes_matched"] == 3


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
