"""Health check and monitoring infrastructure for Automation-Foundry."""
from __future__ import annotations

import logging
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Dict, Any, List, Callable, Optional
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FutureTimeout

logger = logging.getLogger(__name__)


class HealthStatus(str, Enum):
    """Health check status."""
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    UNHEALTHY = "unhealthy"
    UNKNOWN = "unknown"


@dataclass
class HealthCheckResult:
    """Result of a health check.
    
    Attributes:
        name: Check name
        status: Health status
        message: Optional status message
        duration_ms: Check duration in milliseconds
        timestamp: Check timestamp
        metadata: Additional metadata
    """
    name: str
    status: HealthStatus
    message: Optional[str] = None
    duration_ms: Optional[float] = None
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary.
        
        Returns:
            Dictionary representation
        """
        return {
            "name": self.name,
            "status": self.status,
            "message": self.message,
            "duration_ms": self.duration_ms,
            "timestamp": self.timestamp,
            "metadata": self.metadata,
        }


class HealthCheck:
    """Base health check interface."""
    
    def __init__(self, name: str, timeout: float = 5.0):
        """Initialize health check.
        
        Args:
            name: Check name
            timeout: Check timeout in seconds
        """
        self.name = name
        self.timeout = timeout
    
    def check(self) -> HealthCheckResult:
        """Execute health check.
        
        Returns:
            HealthCheckResult
        """
        start = time.perf_counter()
        executor = ThreadPoolExecutor(max_workers=1)
        
        try:
            future = executor.submit(self._execute_check)
            status, message, metadata = future.result(timeout=self.timeout)

            if isinstance(status, bool):
                status = HealthStatus.HEALTHY if status else HealthStatus.UNHEALTHY

            duration_ms = (time.perf_counter() - start) * 1000
            
            return HealthCheckResult(
                name=self.name,
                status=status,
                message=message,
                duration_ms=duration_ms,
                metadata=metadata,
            )
        except FutureTimeout:
            duration_ms = (time.perf_counter() - start) * 1000
            logger.error(f"Health check '{self.name}' timed out after {self.timeout}s")
            return HealthCheckResult(
                name=self.name,
                status=HealthStatus.UNHEALTHY,
                message=f"Check timed out after {self.timeout}s",
                duration_ms=duration_ms,
                metadata={"timeout": True, "timeout_seconds": self.timeout},
            )
        except Exception as exc:
            duration_ms = (time.perf_counter() - start) * 1000
            logger.error(f"Health check '{self.name}' failed: {exc}")
            
            return HealthCheckResult(
                name=self.name,
                status=HealthStatus.UNHEALTHY,
                message=f"Check failed: {exc}",
                duration_ms=duration_ms,
                metadata={"error": str(exc), "error_type": type(exc).__name__},
            )
        finally:
            executor.shutdown(wait=False)
    
    def _execute_check(self) -> tuple[HealthStatus, Optional[str], Dict[str, Any]]:
        """Execute the actual health check logic.
        
        Returns:
            Tuple of (status, message, metadata)
        """
        raise NotImplementedError


class SimpleHealthCheck(HealthCheck):
    """Simple health check using a callable."""
    
    def __init__(self, name: str, check_fn: Callable[[], bool], timeout: float = 5.0):
        """Initialize simple health check.
        
        Args:
            name: Check name
            check_fn: Function that returns True if healthy
            timeout: Check timeout in seconds
        """
        super().__init__(name, timeout)
        self.check_fn = check_fn
    
    def _execute_check(self) -> tuple[HealthStatus, Optional[str], Dict[str, Any]]:
        """Execute check function."""
        is_healthy = self.check_fn()
        status = HealthStatus.HEALTHY if is_healthy else HealthStatus.UNHEALTHY
        return status, None, {}


class HealthMonitor:
    """Health monitoring system with multiple checks.
    
    Features:
    - Multiple health checks
    - Aggregate health status
    - Periodic health checks
    - Health history tracking
    - Configurable thresholds
    """
    
    def __init__(self, service_name: str = "automation-foundry"):
        """Initialize health monitor.
        
        Args:
            service_name: Service name for health reporting
        """
        self.service_name = service_name
        self.checks: Dict[str, HealthCheck] = {}
        self.last_results: Dict[str, HealthCheckResult] = {}
        self.history: List[Dict[str, Any]] = []
        self.max_history_size = 100
        logger.info(f"HealthMonitor initialized for service '{service_name}'")
    
    def register_check(self, check: HealthCheck) -> None:
        """Register a health check.
        
        Args:
            check: Health check to register
        """
        if check.name in self.checks:
            logger.warning(f"Overwriting existing health check '{check.name}'")
        
        self.checks[check.name] = check
        logger.info(f"Registered health check '{check.name}'")
    
    def register_simple_check(
        self,
        name: str,
        check_fn: Callable[[], bool],
        timeout: float = 5.0,
    ) -> None:
        """Register a simple health check.
        
        Args:
            name: Check name
            check_fn: Function that returns True if healthy
            timeout: Check timeout in seconds
        """
        check = SimpleHealthCheck(name, check_fn, timeout)
        self.register_check(check)
    
    def run_checks(self) -> Dict[str, Any]:
        """Run all registered health checks.
        
        Returns:
            Aggregate health report
        """
        start_time = time.time()
        results = {}
        
        logger.debug(f"Running {len(self.checks)} health checks")
        
        for name, check in self.checks.items():
            result = check.check()
            results[name] = result
            self.last_results[name] = result
        
        # Determine aggregate status
        statuses = [r.status for r in results.values()]
        if all(s == HealthStatus.HEALTHY for s in statuses):
            aggregate_status = HealthStatus.HEALTHY
        elif any(s == HealthStatus.UNHEALTHY for s in statuses):
            aggregate_status = HealthStatus.UNHEALTHY
        else:
            aggregate_status = HealthStatus.DEGRADED
        
        duration_ms = (time.time() - start_time) * 1000
        
        report = {
            "service": self.service_name,
            "status": aggregate_status,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "duration_ms": duration_ms,
            "checks": {name: result.to_dict() for name, result in results.items()},
        }
        
        # Add to history
        self.history.append(report)
        if len(self.history) > self.max_history_size:
            self.history.pop(0)
        
        logger.info(
            f"Health check completed: {aggregate_status.value} "
            f"({len([s for s in statuses if s == HealthStatus.HEALTHY])}/{len(statuses)} healthy)"
        )
        
        return report
    
    def get_status(self) -> HealthStatus:
        """Get aggregate health status without executing checks."""
        if not self.last_results:
            return HealthStatus.UNKNOWN

        statuses = [r.status for r in self.last_results.values()]
        if all(s == HealthStatus.HEALTHY for s in statuses):
            return HealthStatus.HEALTHY
        if any(s == HealthStatus.UNHEALTHY for s in statuses):
            return HealthStatus.UNHEALTHY
        return HealthStatus.DEGRADED
    
    def get_history(self, limit: Optional[int] = None) -> List[Dict[str, Any]]:
        """Get health check history.
        
        Args:
            limit: Maximum number of history entries to return
        
        Returns:
            List of historical health reports
        """
        if limit:
            return self.history[-limit:]
        return self.history.copy()
    
    def clear_history(self) -> None:
        """Clear health check history."""
        self.history.clear()
        logger.info("Health check history cleared")
