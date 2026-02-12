"""
Comprehensive tests for observability-pack telemetry and health monitoring.
"""
import pytest
import time
from observability_pack import (
    Tracer,
    Span,
    SpanKind,
    Meter,
    MetricType,
    EventLogger,
    HealthMonitor,
    HealthStatus,
    HealthCheck,
    SimpleHealthCheck,
)


class TestSpan:
    """Test Span functionality."""
    
    def test_span_creation(self):
        """Test basic span creation."""
        span = Span(
            span_id="span-1",
            trace_id="trace-1",
            name="test-operation",
            kind=SpanKind.INTERNAL,
        )
        
        assert span.span_id == "span-1"
        assert span.trace_id == "trace-1"
        assert span.name == "test-operation"
        assert span.kind == SpanKind.INTERNAL
        assert span.status == "ok"
    
    def test_span_add_event(self):
        """Test adding events to span."""
        span = Span(
            span_id="span-1",
            trace_id="trace-1",
            name="test",
        )
        
        span.add_event("validation_started")
        span.add_event("validation_complete", {"items": 10})
        
        assert len(span.events) == 2
        assert span.events[0]["name"] == "validation_started"
        assert span.events[1]["name"] == "validation_complete"
        assert span.events[1]["data"]["items"] == 10
    
    def test_span_set_status(self):
        """Test setting span status."""
        span = Span(span_id="1", trace_id="1", name="test")
        
        span.set_status("error", "Something failed")
        
        assert span.status == "error"
        assert span.error == "Something failed"
    
    def test_span_to_dict(self):
        """Test span serialization."""
        span = Span(span_id="1", trace_id="1", name="test")
        span.add_event("test_event")
        span.set_status("error", "Failed")
        
        data = span.to_dict()
        
        assert data["span_id"] == "1"
        assert data["name"] == "test"
        assert data["status"] == "error"
        assert len(data["events"]) == 1
        assert data["error"] == "Failed"


class TestTracer:
    """Test Tracer functionality."""
    
    def test_tracer_creation(self):
        """Test basic tracer creation."""
        tracer = Tracer(service_name="test-service")
        assert tracer.service_name == "test-service"
    
    def test_tracer_span_context_manager(self):
        """Test using tracer span as context manager."""
        tracer = Tracer(service_name="test")
        
        with tracer.span("test-operation") as span:
            assert span.name == "test-operation"
            assert span.status == "ok"
            span.add_event("processing")
        
        # Span should be completed after context exit
        assert span.end_time is not None
    
    def test_tracer_span_error_handling(self):
        """Test that errors are captured in spans."""
        tracer = Tracer(service_name="test")
        
        with pytest.raises(ValueError):
            with tracer.span("failing-operation") as span:
                raise ValueError("Test error")
        
        # Span should capture the error
        assert span.status == "error"
        assert "Test error" in span.error
    
    def test_tracer_nested_spans(self):
        """Test creating nested spans."""
        tracer = Tracer(service_name="test")
        
        with tracer.span("parent-operation", kind=SpanKind.SERVER) as parent:
            parent_id = parent.span_id
            
            with tracer.span("child-operation", kind=SpanKind.INTERNAL) as child:
                assert child.parent_id == parent_id
                child.add_event("child_work")
            
            parent.add_event("parent_work")
        
        assert parent.parent_id is None
    
    def test_tracer_get_active_trace_id(self):
        """Test getting active trace ID."""
        tracer = Tracer(service_name="test")
        
        assert tracer.get_active_trace_id() is None
        
        with tracer.span("test") as span:
            assert tracer.get_active_trace_id() == span.trace_id
        
        assert tracer.get_active_trace_id() is None


class TestMeter:
    """Test Meter functionality."""
    
    def test_meter_creation(self):
        """Test basic meter creation."""
        meter = Meter()
        assert meter is not None
    
    def test_counter_increment(self):
        """Test counter increments."""
        meter = Meter()
        
        meter.incr("requests.total")
        meter.incr("requests.total")
        meter.incr("requests.total", value=3)
        
        assert meter.counters["requests.total"] == 5
    
    def test_counter_with_labels(self):
        """Test counters with labels."""
        meter = Meter()
        
        meter.incr("requests.total", labels={"method": "GET"})
        meter.incr("requests.total", labels={"method": "GET"})
        meter.incr("requests.total", labels={"method": "POST"})
        
        assert meter.counters["requests.total|method=GET"] == 2
        assert meter.counters["requests.total|method=POST"] == 1
    
    def test_gauge_set(self):
        """Test setting gauge values."""
        meter = Meter()
        
        meter.gauge("queue.size", 10)
        assert meter.gauges["queue.size"] == 10
        
        meter.gauge("queue.size", 15)
        assert meter.gauges["queue.size"] == 15
    
    def test_histogram_observe(self):
        """Test histogram observations."""
        meter = Meter()
        
        meter.observe("request.duration", 0.1)
        meter.observe("request.duration", 0.2)
        meter.observe("request.duration", 0.15)
        
        assert "request.duration" in meter.histograms
        assert len(meter.histograms["request.duration"]) == 3
    
    def test_histogram_statistics(self):
        """Test histogram statistics calculation."""
        meter = Meter()
        
        # Add some values
        values = [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0]
        for v in values:
            meter.observe("test.metric", v)
        
        stats = meter.get_histogram_stats("test.metric")
        
        assert stats["count"] == 10
        assert stats["sum"] == sum(values)
        assert stats["min"] == 0.1
        assert stats["max"] == 1.0
        assert 0.4 < stats["mean"] < 0.6
        assert 0.8 <= stats["p95"] <= 1.0
        assert 0.9 <= stats["p99"] <= 1.0
    
    def test_timer_context_manager(self):
        """Test timer context manager."""
        meter = Meter()
        
        with meter.timer("operation.duration"):
            time.sleep(0.1)
        
        assert "operation.duration" in meter.histograms
        assert len(meter.histograms["operation.duration"]) == 1
        assert meter.histograms["operation.duration"][0] >= 0.1
    
    def test_get_metrics(self):
        """Test getting all metrics."""
        meter = Meter()
        
        meter.incr("counter1")
        meter.incr("counter1")
        meter.gauge("gauge1", 100)
        meter.observe("hist1", 0.5)
        
        metrics = meter.get_metrics()
        
        assert metrics["counters"]["counter1"] == 2
        assert metrics["gauges"]["gauge1"] == 100
        assert metrics["histograms"]["hist1"]["count"] == 1


class TestEventLogger:
    """Test EventLogger functionality."""
    
    def test_logger_creation(self):
        """Test basic logger creation."""
        logger = EventLogger(service_name="test-service")
        assert logger.service_name == "test-service"
    
    def test_log_event(self):
        """Test logging events."""
        events = []
        
        def sink(event: dict):
            events.append(event)
        
        logger = EventLogger(service_name="test")
        logger.add_sink(sink)
        
        logger.log(
            event_type="user.created",
            data={"user_id": "123", "email": "test@example.com"},
        )
        
        assert len(events) == 1
        assert events[0]["event_type"] == "user.created"
        assert events[0]["service"] == "test"
        assert events[0]["data"]["user_id"] == "123"
        assert "event_id" in events[0]
        assert "timestamp" in events[0]
    
    def test_multiple_sinks(self):
        """Test logging to multiple sinks."""
        events1 = []
        events2 = []
        
        logger = EventLogger(service_name="test")
        logger.add_sink(lambda e: events1.append(e))
        logger.add_sink(lambda e: events2.append(e))
        
        logger.log("test.event", {"data": "value"})
        
        assert len(events1) == 1
        assert len(events2) == 1
        assert events1[0]["event_id"] == events2[0]["event_id"]
    
    def test_buffering(self):
        """Test event buffering."""
        events = []
        
        logger = EventLogger(service_name="test", buffer_size=3)
        logger.add_sink(lambda e: events.append(e))
        
        # Log 2 events (below buffer size)
        logger.log("event1", {})
        logger.log("event2", {})
        
        # Should not flush yet
        assert len(events) == 0
        
        # Log 3rd event (reaches buffer size)
        logger.log("event3", {})
        
        # Should flush now
        assert len(events) == 3
    
    def test_manual_flush(self):
        """Test manual flush."""
        events = []
        
        logger = EventLogger(service_name="test", buffer_size=10)
        logger.add_sink(lambda e: events.append(e))
        
        logger.log("event1", {})
        logger.log("event2", {})
        
        # Buffer not full yet
        assert len(events) == 0
        
        # Manual flush
        logger.flush()
        
        assert len(events) == 2


class TestHealthMonitor:
    """Test HealthMonitor functionality."""
    
    def test_monitor_creation(self):
        """Test basic monitor creation."""
        monitor = HealthMonitor()
        assert monitor is not None
    
    def test_register_simple_check(self):
        """Test registering simple health checks."""
        monitor = HealthMonitor()
        
        def check_database() -> bool:
            return True
        
        monitor.register_simple_check("database", check_database)
        
        status = monitor.get_status()
        assert status == HealthStatus.UNKNOWN  # Not run yet
    
    def test_run_checks_all_healthy(self):
        """Test running checks when all are healthy."""
        monitor = HealthMonitor()
        
        monitor.register_simple_check("service1", lambda: True)
        monitor.register_simple_check("service2", lambda: True)
        
        result = monitor.run_checks()
        
        assert result["status"] == HealthStatus.HEALTHY
        assert result["checks"]["service1"]["status"] == HealthStatus.HEALTHY
        assert result["checks"]["service2"]["status"] == HealthStatus.HEALTHY
    
    def test_run_checks_with_unhealthy(self):
        """Test running checks when some are unhealthy."""
        monitor = HealthMonitor()
        
        monitor.register_simple_check("healthy_service", lambda: True)
        monitor.register_simple_check("unhealthy_service", lambda: False)
        
        result = monitor.run_checks()
        
        assert result["status"] == HealthStatus.UNHEALTHY
        assert result["checks"]["healthy_service"]["status"] == HealthStatus.HEALTHY
        assert result["checks"]["unhealthy_service"]["status"] == HealthStatus.UNHEALTHY
    
    def test_run_checks_with_exception(self):
        """Test that exceptions are handled gracefully."""
        monitor = HealthMonitor()
        
        def failing_check() -> bool:
            raise RuntimeError("Check failed")
        
        monitor.register_simple_check("failing", failing_check)
        
        result = monitor.run_checks()
        
        assert result["status"] == HealthStatus.UNHEALTHY
        assert result["checks"]["failing"]["status"] == HealthStatus.UNHEALTHY
        assert "Check failed" in result["checks"]["failing"]["message"]
    
    def test_health_check_timeout(self):
        """Test health check timeout."""
        monitor = HealthMonitor()
        
        def slow_check() -> bool:
            time.sleep(1.0)
            return True
        
        check = SimpleHealthCheck("slow", slow_check, timeout=0.1)
        monitor.register_check(check)
        
        result = monitor.run_checks()
        
        # Should timeout and be unhealthy
        assert result["checks"]["slow"]["status"] == HealthStatus.UNHEALTHY
    
    def test_health_history(self):
        """Test health check history."""
        monitor = HealthMonitor()
        
        monitor.register_simple_check("test", lambda: True)
        
        # Run checks multiple times
        monitor.run_checks()
        monitor.run_checks()
        monitor.run_checks()
        
        history = monitor.get_history()
        
        assert len(history) == 3
        assert all(h["status"] == HealthStatus.HEALTHY for h in history)
    
    def test_health_history_limit(self):
        """Test health history is limited."""
        monitor = HealthMonitor()
        
        monitor.register_simple_check("test", lambda: True)
        
        # Run more than max history (100)
        for _ in range(150):
            monitor.run_checks()
        
        history = monitor.get_history()
        
        # Should be capped at 100
        assert len(history) == 100


class TestCustomHealthCheck:
    """Test custom HealthCheck implementations."""
    
    def test_custom_health_check(self):
        """Test implementing custom HealthCheck."""
        
        class DatabaseHealthCheck(HealthCheck):
            def __init__(self):
                super().__init__(name="database", timeout=5.0)
                self.connected = True
            
            def _execute_check(self) -> tuple[bool, str, dict]:
                if not self.connected:
                    return False, "Database not connected", {}
                return True, "Database operational", {"connections": 10}
        
        monitor = HealthMonitor()
        db_check = DatabaseHealthCheck()
        monitor.register_check(db_check)
        
        result = monitor.run_checks()
        
        assert result["checks"]["database"]["status"] == HealthStatus.HEALTHY
        assert result["checks"]["database"]["message"] == "Database operational"
        assert result["checks"]["database"]["metadata"]["connections"] == 10


class TestIntegration:
    """Integration tests for complete observability workflows."""
    
    def test_traced_operation_with_metrics(self):
        """Test combining tracing and metrics."""
        tracer = Tracer(service_name="api")
        meter = Meter()
        
        with tracer.span("handle_request", kind=SpanKind.SERVER) as span:
            meter.incr("requests.total", labels={"endpoint": "/users"})
            
            with meter.timer("request.duration"):
                # Simulate work
                time.sleep(0.01)
                span.add_event("processing_complete")
            
            meter.incr("requests.success")
        
        # Verify metrics
        metrics = meter.get_metrics()
        assert metrics["counters"]["requests.total|endpoint=/users"] == 1
        assert metrics["counters"]["requests.success"] == 1
        assert "request.duration" in metrics["histograms"]
        
        # Verify span
        assert span.status == "ok"
        assert len(span.events) == 1
    
    def test_full_observability_stack(self):
        """Test using tracer, meter, logger, and health together."""
        tracer = Tracer(service_name="order-service")
        meter = Meter()
        events = []
        logger = EventLogger(service_name="order-service")
        logger.add_sink(lambda e: events.append(e))
        monitor = HealthMonitor()
        monitor.register_simple_check("database", lambda: True)
        monitor.register_simple_check("cache", lambda: True)
        
        # Simulate processing an order
        with tracer.span("process_order", kind=SpanKind.INTERNAL) as span:
            meter.incr("orders.received")
            
            span.add_event("validation_started")
            # Validate order...
            span.add_event("validation_complete")
            
            with meter.timer("order.processing_time"):
                # Process order...
                time.sleep(0.01)
            
            logger.log(
                "order.processed",
                {
                    "order_id": "ORD-123",
                    "amount": 99.99,
                    "trace_id": span.trace_id,
                },
            )
            
            meter.incr("orders.processed")
        
        # Check health
        health = monitor.run_checks()
        
        # Verify everything
        assert span.status == "ok"
        assert len(span.events) == 2
        assert meter.counters["orders.received"] == 1
        assert meter.counters["orders.processed"] == 1
        assert len(events) == 1
        assert events[0]["data"]["order_id"] == "ORD-123"
        assert health["status"] == HealthStatus.HEALTHY


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
