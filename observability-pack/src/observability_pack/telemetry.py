from __future__ import annotations

import logging
import time
import uuid
import contextvars
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Dict, Any, List, Callable, Optional

logger = logging.getLogger(__name__)


class SpanKind(str, Enum):
    """OpenTelemetry span kinds."""
    INTERNAL = "internal"
    SERVER = "server"
    CLIENT = "client"
    PRODUCER = "producer"
    CONSUMER = "consumer"


class MetricType(str, Enum):
    """Metric types."""
    COUNTER = "counter"
    GAUGE = "gauge"
    HISTOGRAM = "histogram"


@dataclass
class Span:
    """Distributed tracing span with OpenTelemetry semantics."""

    span_id: str
    trace_id: str
    name: str
    kind: SpanKind = SpanKind.INTERNAL
    start_time: float = field(default_factory=time.time)
    end_time: Optional[float] = None
    attributes: Dict[str, Any] = field(default_factory=dict)
    parent_id: Optional[str] = None
    status: str = "ok"
    error: Optional[str] = None
    events: List[Dict[str, Any]] = field(default_factory=list)

    @property
    def duration_ms(self) -> float:
        """Duration in milliseconds."""
        if self.end_time is None:
            return 0.0
        return (self.end_time - self.start_time) * 1000

    @property
    def duration_seconds(self) -> float:
        """Duration in seconds."""
        if self.end_time is None:
            return 0.0
        return self.end_time - self.start_time

    def add_event(self, name: str, attributes: Optional[Dict[str, Any]] = None) -> None:
        """Add event to span."""
        self.events.append({
            "name": name,
            "timestamp": time.time(),
            "data": attributes or {},
        })

    def set_status(self, status: str, description: Optional[str] = None) -> None:
        """Set span status."""
        self.status = status
        self.error = description
        if description:
            self.attributes["status.description"] = description

    def to_dict(self) -> Dict[str, Any]:
        """Convert span to dictionary for export."""
        return {
            "name": self.name,
            "span_id": self.span_id,
            "trace_id": self.trace_id,
            "parent_id": self.parent_id,
            "kind": self.kind.value,
            "start_time": self.start_time,
            "end_time": self.end_time,
            "duration_ms": self.duration_ms,
            "attributes": self.attributes,
            "status": self.status,
            "error": self.error,
            "events": self.events,
        }


class Tracer:
    """Distributed tracer with OpenTelemetry-compatible features.
    
    Features:
    - Span creation and management
    - Context propagation (thread-safe using contextvars)
    - Parent-child span relationships
    - Event recording within spans
    - Batch export capabilities
    """

    def __init__(self, service_name: str = "automation-foundry", max_spans: int = 1000) -> None:
        """Initialize tracer.
        
        Args:
            service_name: Service name for all spans
            max_spans: Maximum number of completed spans to retain in memory
        """
        self.service_name = service_name
        self.max_spans = max_spans
        self.spans: List[Span] = []
        
        # Context variables for thread-safe state management
        self._active_span_var = contextvars.ContextVar(f"active_span_{uuid.uuid4()}", default=None)
        self._trace_id_var = contextvars.ContextVar(f"trace_id_{uuid.uuid4()}", default=None)
        
        logger.info(f"Tracer initialized for service '{service_name}'")

    @contextmanager
    def span(self, name: str, kind: SpanKind = SpanKind.INTERNAL, **attributes: Any):
        """Create a traced span context.
        
        Args:
            name: Span operation name
            kind: Span kind
            **attributes: Span attributes
        
        Yields:
            Span object for adding events/attributes
        """
        # Get parent context from context var
        parent_span = self._active_span_var.get()
        parent_id = parent_span.span_id if parent_span else None
        
        # Handle trace ID
        trace_id = self._trace_id_var.get()
        reset_trace_id_token = None
        
        if not trace_id:
            trace_id = str(uuid.uuid4())
            reset_trace_id_token = self._trace_id_var.set(trace_id)
        
        span_obj = Span(
            name=name,
            trace_id=trace_id,
            span_id=str(uuid.uuid4()),
            parent_id=parent_id,
            kind=kind,
            attributes={**attributes, "service.name": self.service_name},
            start_time=time.time(),
        )
        
        # Set new active span
        reset_span_token = self._active_span_var.set(span_obj)
        
        try:
            logger.debug(f"Started span '{name}' [span_id={span_obj.span_id}, trace_id={span_obj.trace_id}]")
            yield span_obj
            span_obj.set_status("ok")
        except Exception as exc:
            span_obj.set_status("error", str(exc))
            span_obj.attributes["error"] = True
            span_obj.attributes["error.type"] = type(exc).__name__
            span_obj.attributes["error.message"] = str(exc)
            raise
        finally:
            span_obj.end_time = time.time()
            
            # Restore previous context
            self._active_span_var.reset(reset_span_token)
            if reset_trace_id_token:
                self._trace_id_var.reset(reset_trace_id_token)
            
            # Store span with limit enforcement
            if len(self.spans) >= self.max_spans:
                self.spans.pop(0)
            self.spans.append(span_obj)
            
            logger.debug(f"Completed span '{name}' in {span_obj.duration_ms:.2f}ms [status={span_obj.status}]")
    
    def get_active_span(self) -> Optional[Span]:
        """Get currently active span.
        
        Returns:
            Active span or None
        """
        return self._active_span_var.get()

    def get_active_trace_id(self) -> Optional[str]:
        """Return the current active trace id if present."""
        return self._trace_id_var.get()
    
    def export_spans(self, format: str = "json") -> List[Dict[str, Any]]:
        """Export collected spans.
        
        Args:
            format: Export format (currently only 'json' supported)
        
        Returns:
            List of span dictionaries
        """
        return [span.to_dict() for span in self.spans]
    
    def clear_spans(self) -> None:
        """Clear all collected spans."""
        count = len(self.spans)
        self.spans.clear()
        logger.debug(f"Cleared {count} spans from tracer")


@dataclass
class Metric:
    """Metric data point."""
    name: str
    value: float
    type: MetricType
    timestamp: float
    labels: Dict[str, str] = field(default_factory=dict)


class Meter:
    """Metrics collection with support for counters, gauges, and histograms.
    
    Features:
    - Counter metrics (monotonically increasing)
    - Gauge metrics (point-in-time values)
    - Histogram metrics (value distribution)
    - Label/tag support
    - Metric aggregation
    """

    def __init__(self) -> None:
        """Initialize meter."""
        self.counters: Dict[str, float] = {}
        self.gauges: Dict[str, float] = {}
        self.histograms: Dict[str, List[float]] = {}
        self._metric_history: List[Metric] = []
        logger.debug("Meter initialized")

    def incr(self, name: str, value: float = 1.0, labels: Optional[Dict[str, str]] = None) -> None:
        """Increment a counter metric.
        
        Args:
            name: Metric name
            value: Increment value (default: 1.0)
            labels: Optional labels/tags
        """
        key = self._make_key(name, labels)
        self.counters[key] = self.counters.get(key, 0) + value
        
        self._metric_history.append(Metric(
            name=name,
            value=value,
            type=MetricType.COUNTER,
            timestamp=time.time(),
            labels=labels or {},
        ))
    
    def gauge(self, name: str, value: float, labels: Optional[Dict[str, str]] = None) -> None:
        """Set a gauge metric.
        
        Args:
            name: Metric name
            value: Gauge value
            labels: Optional labels/tags
        """
        key = self._make_key(name, labels)
        self.gauges[key] = value
        
        self._metric_history.append(Metric(
            name=name,
            value=value,
            type=MetricType.GAUGE,
            timestamp=time.time(),
            labels=labels or {},
        ))
    
    def observe(self, name: str, value: float, labels: Optional[Dict[str, str]] = None) -> None:
        """Record a histogram observation.
        
        Args:
            name: Metric name
            value: Observed value
            labels: Optional labels/tags
        """
        key = self._make_key(name, labels)
        if key not in self.histograms:
            self.histograms[key] = []
        self.histograms[key].append(value)
        
        self._metric_history.append(Metric(
            name=name,
            value=value,
            type=MetricType.HISTOGRAM,
            timestamp=time.time(),
            labels=labels or {},
        ))
    
    @contextmanager
    def timer(self, name: str, labels: Optional[Dict[str, str]] = None):
        """Time a block of code and record as histogram.
        
        Args:
            name: Metric name
            labels: Optional labels/tags
        """
        start = time.perf_counter()
        try:
            yield
        finally:
            duration = time.perf_counter() - start
            self.observe(name, duration, labels)
    
    def _make_key(self, name: str, labels: Optional[Dict[str, str]]) -> str:
        """Create metric key from name and labels."""
        if not labels:
            return name
        label_str = ",".join(f"{k}={v}" for k, v in sorted(labels.items()))
        return f"{name}|{label_str}"
    
    def get_histogram_stats(self, name: str, labels: Optional[Dict[str, str]] = None) -> Dict[str, float]:
        """Get statistics for a histogram metric.
        
        Args:
            name: Metric name
            labels: Optional labels
        
        Returns:
            Dictionary with min, max, avg, p50, p95, p99
        """
        key = self._make_key(name, labels)
        values = self.histograms.get(key, [])
        
        if not values:
            return {}
        
        sorted_values = sorted(values)
        n = len(sorted_values)
        total = sum(sorted_values)
        
        return {
            "count": n,
            "sum": total,
            "min": sorted_values[0],
            "max": sorted_values[-1],
            "mean": total / n,
            "p50": sorted_values[int(n * 0.5)],
            "p95": sorted_values[int(n * 0.95)],
            "p99": sorted_values[int(n * 0.99)],
        }
    
    def get_metrics(self) -> Dict[str, Any]:
        """Return current metrics snapshot with aggregates."""
        return {
            "counters": self.counters.copy(),
            "gauges": self.gauges.copy(),
            "histograms": {name: self.get_histogram_stats(name) for name in self.histograms.keys()},
        }
    
    def clear_metrics(self) -> None:
        """Clear all metrics."""
        self.counters.clear()
        self.gauges.clear()
        self.histograms.clear()
        self._metric_history.clear()
        logger.debug("Meter metrics cleared")


class EventLogger:
    """Structured event logger with sink support."""

    def __init__(self, service_name: str = "automation-foundry", buffer_size: int = 1, sinks: Optional[List[Callable[[Dict[str, Any]], None]]] = None):
        self.service_name = service_name
        self.buffer_size = buffer_size
        self.sinks = list(sinks) if sinks else []
        self._buffer: List[Dict[str, Any]] = []
        logger.debug(f"EventLogger initialized with {len(self.sinks)} sinks")

    def add_sink(self, sink: Callable[[Dict[str, Any]], None]) -> None:
        """Add an event sink."""
        self.sinks.append(sink)

    def _emit_to_sinks(self, event: Dict[str, Any]) -> None:
        for sink in self.sinks:
            try:
                sink(event)
            except Exception as exc:
                logger.error(f"Failed to emit event to sink: {exc}")

    def log(self, event_type: str, data: Dict[str, Any]) -> None:
        """Log a structured event."""
        event = {
            "event_type": event_type,
            "data": data,
            "service": self.service_name,
            "event_id": str(uuid.uuid4()),
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }

        self._buffer.append(event)

        if len(self._buffer) >= self.buffer_size:
            self.flush()

    def flush(self) -> List[Dict[str, Any]]:
        """Flush buffered events to sinks."""
        events = self._buffer.copy()
        self._buffer.clear()

        for event in events:
            self._emit_to_sinks(event)

        return events
