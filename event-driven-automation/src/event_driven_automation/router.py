from __future__ import annotations

import logging
import threading
import time
import uuid
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from enum import IntEnum
from typing import Callable, Dict, Any, List, Optional
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FutureTimeout

logger = logging.getLogger(__name__)


class EventError(Exception):
    """Base exception for event processing errors."""


class ValidationError(EventError):
    """Raised when event validation fails."""


class RoutingError(EventError):
    """Raised when event routing fails."""


class EventPriority(IntEnum):
    """Event priority levels with ordering support."""
    LOW = 0
    NORMAL = 1
    HIGH = 2
    CRITICAL = 3


@dataclass
class Event:
    """Event with comprehensive metadata and validation.
    
    Attributes:
        id: Unique event identifier
        type: Event type (e.g., 'user.created', 'order.placed')
        source: Event source/origin
        payload: Event data payload
        subject: Optional subject/entity ID
        metadata: Additional metadata
        timestamp: Event timestamp (auto-generated if not provided)
        priority: Event priority level
        correlation_id: Correlation ID for tracing
    """
    type: str
    source: str
    id: Optional[str] = None
    payload: Dict[str, Any] = field(default_factory=dict)
    subject: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None
    timestamp: Optional[float] = None
    priority: EventPriority = EventPriority.NORMAL
    correlation_id: Optional[str] = None
    
    def __post_init__(self) -> None:
        """Validate and normalize event data."""
        if not self.id:
            self.id = str(uuid.uuid4())
        if not self.type:
            raise ValidationError("Event type cannot be empty")
        if not self.source:
            raise ValidationError("Event source cannot be empty")
        if self.timestamp is None:
            self.timestamp = time.time()
        if self.correlation_id is None:
            self.correlation_id = self.id
        if self.metadata is None:
            self.metadata = {}
        
        logger.debug(f"Event created: {self.type} from {self.source} [id={self.id}]")


@dataclass
class RouteResult:
    """Result of event route processing."""
    route_name: str
    success: bool
    output: Any = None
    error: Optional[Exception] = None
    duration: Optional[float] = None
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


@dataclass
class Route:
    """Event route definition with predicate and handler.
    
    Attributes:
        name: Route identifier
        predicate: Function to determine if event matches this route
        handler: Function to process matched events
        priority: Route priority (higher priority routes evaluated first)
        enabled: Whether route is active
        max_retries: Maximum retry attempts on handler failure
        timeout: Handler timeout in seconds
    """
    name: str
    predicate: Callable[[Event], bool]
    handler: Callable[[Event], Any]
    priority: EventPriority = EventPriority.NORMAL
    enabled: bool = True
    max_retries: int = 3
    timeout: Optional[float] = None
    
    def __post_init__(self) -> None:
        """Validate route configuration."""
        if not self.name:
            raise ValidationError("Route name cannot be empty")
        if not callable(self.predicate):
            raise ValidationError(f"Predicate must be callable for route '{self.name}'")
        if not callable(self.handler):
            raise ValidationError(f"Handler must be callable for route '{self.name}'")
        if self.max_retries < 0:
            raise ValidationError(f"max_retries must be non-negative for route '{self.name}'")


class EventRouter:
    """Enterprise-grade event router with retry, metrics, and dead-letter handling.
    
    Features:
    - Priority-based routing
    - Automatic retry with backoff
    - Dead-letter queue for failed events
    - Comprehensive metrics and logging
    - Handler timeout enforcement
    - Thread-safe metrics and DLQ access
    """

    def __init__(self, enable_metrics: bool = True, max_workers: Optional[int] = None) -> None:
        """Initialize event router.
        
        Args:
            enable_metrics: Enable metrics collection
            max_workers: Maximum number of worker threads for handling timeouts. 
                         If None, defaults to min(32, os.cpu_count() + 4).
        """
        self._routes: List[Route] = []
        self._enable_metrics = enable_metrics
        self._metrics: Dict[str, Any] = {
            "events_received": 0,
            "events_dispatched": 0,
            "events_failed": 0,
            "routes_matched": 0,
            "handler_errors": 0,
        }
        self._dead_letter_queue: List[Dict[str, Any]] = []
        self._lock = threading.Lock()
        self._executor = ThreadPoolExecutor(max_workers=max_workers, thread_name_prefix="EventRouterWorker")
        logger.info("EventRouter initialized")

    @property
    def enable_metrics(self) -> bool:
        """Whether metrics collection is enabled."""
        return self._enable_metrics

    def shutdown(self, wait: bool = True) -> None:
        """Shutdown the router and its executor.
        
        Args:
            wait: Wait for pending futures to complete
        """
        self._executor.shutdown(wait=wait)
        logger.info("EventRouter shutdown")

    def add_route(self, route: Route) -> None:
        """Add a route to the router.
        
        Args:
            route: Route definition to add
        
        Raises:
            ValidationError: If route configuration is invalid
        """
        with self._lock:
            if any(r.name == route.name for r in self._routes):
                raise ValidationError(f"Route '{route.name}' already exists")
            
            self._routes.append(route)
            # Sort by priority (descending)
            self._routes.sort(key=lambda r: r.priority, reverse=True)
        logger.info(f"Added route '{route.name}' with priority {route.priority}")

    def dispatch(self, event: Event) -> List[RouteResult]:
        """Dispatch event to matching routes.
        
        Args:
            event: Event to dispatch
        
        Returns:
            List of RouteResult objects
        
        Raises:
            ValidationError: If event is invalid
        """
        if self._enable_metrics:
            with self._lock:
                self._metrics["events_received"] += 1
                self._metrics["events_dispatched"] += 1
        
        logger.info(f"Dispatching event {event.type} [id={event.id}, priority={event.priority}]")
        results: List[RouteResult] = []
        matched_routes = 0

        # Create a snapshot of routes to iterate safely
        with self._lock:
            routes_snapshot = list(self._routes)

        for route in routes_snapshot:
            if not route.enabled:
                logger.debug(f"Skipping disabled route '{route.name}'")
                continue
            
            try:
                # Predicates are synchronous and should be fast. 
                # If they need to be async or heavy, they should be designed differently.
                if route.predicate(event):
                    matched_routes += 1
                    logger.debug(f"Event matched route '{route.name}'")
                    result = self._execute_handler_with_retry(route, event)
                    results.append(result)
                    
                    if result.success:
                        logger.info(f"Route '{route.name}' processed event successfully in {result.duration:.3f}s")
                    else:
                        logger.error(f"Route '{route.name}' failed to process event: {result.error}")
                        with self._lock:
                            self._dead_letter_queue.append({
                                "event": asdict(event),
                                "error": str(result.error) if result.error else None,
                            })
            
            except Exception as exc:
                logger.error(f"Predicate evaluation failed for route '{route.name}': {exc}")
                if self._enable_metrics:
                    with self._lock:
                        self._metrics["handler_errors"] += 1
        
        if self._enable_metrics:
            with self._lock:
                self._metrics["routes_matched"] += matched_routes
                if any(not r.success for r in results):
                    self._metrics["events_failed"] += 1
        
        if not matched_routes:
            logger.warning(f"No routes matched event {event.type} [id={event.id}]")
        
        return results
    
    def _execute_handler_with_retry(self, route: Route, event: Event) -> RouteResult:
        """Execute route handler with retry logic.
        
        Args:
            route: Route to execute
            event: Event to process
        
        Returns:
            RouteResult with execution details
        """
        retry_count = 0
        last_error: Optional[Exception] = None

        while retry_count <= route.max_retries:
            start_time = time.time()
            
            try:
                if retry_count > 0:
                    delay = 0.5 * (2 ** (retry_count - 1))  # Exponential backoff
                    logger.info(f"Retrying route '{route.name}' after {delay}s (attempt {retry_count + 1}/{route.max_retries + 1})")
                    time.sleep(delay)
                
                if route.timeout:
                    # Use shared executor
                    future = self._executor.submit(route.handler, event)
                    output = future.result(timeout=route.timeout)
                else:
                    output = route.handler(event)
                duration = time.time() - start_time
                
                return RouteResult(
                    route_name=route.name,
                    success=True,
                    output=output,
                    duration=duration,
                )
            
            except FutureTimeout:
                duration = time.time() - start_time
                last_error = TimeoutError(f"Handler for route '{route.name}' timed out after {route.timeout}s")
                retry_count += 1
                logger.error(last_error)
            except Exception as exc:
                duration = time.time() - start_time
                last_error = exc
                retry_count += 1
                
                if retry_count <= route.max_retries:
                    logger.warning(f"Route '{route.name}' handler failed, will retry: {exc}")
                else:
                    logger.error(f"Route '{route.name}' handler failed after {retry_count} attempts: {exc}")
                    if self._enable_metrics:
                        with self._lock:
                            self._metrics["handler_errors"] += 1
        
        return RouteResult(
            route_name=route.name,
            success=False,
            error=last_error,
            duration=duration,
        )

    def clear(self) -> None:
        """Clear all routes and reset metrics."""
        with self._lock:
            self._routes.clear()
            self._metrics = {
                "events_received": 0,
                "events_dispatched": 0,
                "events_failed": 0,
                "routes_matched": 0,
                "handler_errors": 0,
            }
            self._dead_letter_queue.clear()
        logger.info("EventRouter cleared")
    
    def get_metrics(self) -> Dict[str, Any]:
        """Get router metrics.
        
        Returns:
            Dictionary of metrics
        """
        with self._lock:
            return self._metrics.copy()
    
    def get_dead_letter_queue(self) -> List[Dict[str, Any]]:
        """Get dead letter queue contents.
        
        Returns:
            List of failed events and their errors
        """
        with self._lock:
            return self._dead_letter_queue.copy()
    
    def drain_dead_letter_queue(self) -> List[Dict[str, Any]]:
        """Get and clear dead letter queue.
        
        Returns:
            List of failed events and their errors
        """
        with self._lock:
            items = self._dead_letter_queue.copy()
            self._dead_letter_queue.clear()
        logger.info(f"Drained {len(items)} items from dead letter queue")
        return items
