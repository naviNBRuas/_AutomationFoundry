from __future__ import annotations

import abc
import asyncio
import inspect
import logging
import time
import uuid
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
from enum import Enum
from typing import Callable, Any, List, Dict, Optional, Union, Awaitable

logger = logging.getLogger(__name__)


class SagaError(Exception):
    """Base exception for saga-related errors."""


class CompensationError(SagaError):
    """Raised when compensation fails."""


class ValidationError(SagaError):
    """Raised when saga validation fails."""


class StepStatus(str, Enum):
    """Saga step execution status."""
    PENDING = "pending"
    RUNNING = "running"
    SUCCESS = "success"
    FAILED = "failed"
    COMPENSATED = "compensated"
    ROLLBACK_FAILED = "rollback_failed"
    SKIPPED = "skipped"


@dataclass
class SagaStepResult:
    """Result of saga step execution with comprehensive metadata.
    
    Attributes:
        name: Step name
        status: Execution status
        forward_output: Output from forward execution
        rollback_output: Output from compensation/rollback
        error: Error that occurred during execution
        start_time: Step start timestamp
        end_time: Step end timestamp
        retry_count: Number of retries attempted
        idempotency_key: Key for idempotent execution
        metadata: Additional metadata
    """
    name: str
    status: StepStatus
    forward_output: Any = None
    rollback_output: Any = None
    error: Optional[BaseException] = None
    start_time: Optional[float] = None
    end_time: Optional[float] = None
    retry_count: int = 0
    idempotency_key: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    @property
    def duration(self) -> Optional[float]:
        """Calculate execution duration in seconds."""
        if self.start_time and self.end_time:
            return self.end_time - self.start_time
        return None

    @property
    def step_name(self) -> str:
        """Alias for step name (for test compatibility)."""
        return self.name

    @property
    def output(self) -> Any:
        """Return forward output if present, otherwise rollback output."""
        return self.forward_output if self.forward_output is not None else self.rollback_output

    def to_dict(self) -> Dict[str, Any]:
        """Convert result to dictionary for serialization."""
        data = asdict(self)
        if self.error:
            data['error'] = str(self.error)
        return data


class SagaObserver(abc.ABC):
    """Observer interface for saga execution events."""
    
    @abc.abstractmethod
    def on_step_start(self, saga_id: str, step: SagaStep, context: Dict[str, Any]) -> None:
        """Called when a step starts execution."""
        pass

    @abc.abstractmethod
    def on_step_success(self, saga_id: str, result: SagaStepResult) -> None:
        """Called when a step completes successfully."""
        pass

    @abc.abstractmethod
    def on_step_failure(self, saga_id: str, result: SagaStepResult) -> None:
        """Called when a step fails."""
        pass

    @abc.abstractmethod
    def on_saga_start(self, saga_id: str, context: Dict[str, Any]) -> None:
        """Called when saga execution starts."""
        pass

    @abc.abstractmethod
    def on_saga_finish(self, saga_id: str, results: List[SagaStepResult], duration: float) -> None:
        """Called when saga execution finishes."""
        pass

    @abc.abstractmethod
    def on_compensation_start(self, saga_id: str, step: SagaStep) -> None:
        """Called when compensation starts for a step."""
        pass


@dataclass
class SagaStep:
    """Saga step definition with forward and rollback handlers.
    
    Attributes:
        name: Step identifier
        forward: Forward execution handler (sync or async)
        rollback: Compensation/rollback handler (sync or async)
        max_retries: Maximum retry attempts for forward execution
        timeout: Execution timeout in seconds
        idempotent: Whether step is idempotent
        critical: Whether step failure should halt saga immediately
    """
    name: str
    forward: Callable[[Dict[str, Any]], Union[Any, Awaitable[Any]]]
    rollback: Callable[[Dict[str, Any]], Union[Any, Awaitable[Any]]]
    max_retries: int = 3
    timeout: Optional[float] = None
    idempotent: bool = False
    critical: bool = True
    
    def __post_init__(self) -> None:
        """Validate step configuration."""
        if not self.name:
            raise ValidationError("Step name cannot be empty")
        if not callable(self.forward):
            raise ValidationError(f"Forward handler must be callable for step '{self.name}'")
        if not callable(self.rollback):
            raise ValidationError(f"Rollback handler must be callable for step '{self.name}'")
        if self.max_retries < 0:
            raise ValidationError(f"max_retries must be non-negative for step '{self.name}'")


class Saga:
    """Enterprise-grade saga orchestrator with compensation and state tracking.
    
    Features:
    - Automatic compensation on failure
    - Retry logic for forward execution
    - Idempotency tracking
    - Comprehensive state management
    - Timeout enforcement
    - Dead-letter handling for compensation failures
    - Asyncio support
    - Telemetry via observers
    """

    def __init__(self, steps: List[SagaStep], saga_id: Optional[str] = None):
        """Initialize saga.
        
        Args:
            steps: List of saga steps to execute
            saga_id: Optional saga identifier (generated if not provided)
        
        Raises:
            ValidationError: If saga configuration is invalid
        """
        # Check for duplicate step names
        step_names = [s.name for s in steps]
        if len(step_names) != len(set(step_names)):
            duplicates = [name for name in step_names if step_names.count(name) > 1]
            raise ValidationError(f"Duplicate step names found: {set(duplicates)}")
        
        self.steps = steps
        self.saga_id = saga_id or str(uuid.uuid4())
        self._idempotency_store: Dict[str, Any] = {}
        self.observers: List[SagaObserver] = []
        logger.info(f"Saga '{self.saga_id}' initialized with {len(steps)} steps")

    def add_observer(self, observer: SagaObserver) -> None:
        """Register an observer for saga events."""
        self.observers.append(observer)

    def _notify(self, method: str, *args, **kwargs) -> None:
        """Notify all observers of an event."""
        for observer in self.observers:
            try:
                getattr(observer, method)(*args, **kwargs)
            except Exception as e:
                logger.error(f"Observer {observer} failed on {method}: {e}")

    def execute(self, context: Optional[Dict[str, Any]] = None, idempotency_key: Optional[str] = None) -> List[SagaStepResult]:
        """Execute saga synchronously with automatic compensation on failure.
        
        Args:
            context: Initial execution context
            idempotency_key: Optional key to reuse idempotent step results
        
        Returns:
            List of SagaStepResult objects
        """
        ctx: Dict[str, Any] = context.copy() if context else {}
        saga_execution_id = idempotency_key or self.saga_id
        ctx["saga_id"] = saga_execution_id
        ctx["started_at"] = datetime.now(timezone.utc).isoformat()
        
        results: List[SagaStepResult] = []
        completed: List[tuple[SagaStep, SagaStepResult]] = []
        
        logger.info(f"Starting saga execution [saga_id={self.saga_id}]")
        self._notify("on_saga_start", self.saga_id, ctx)
        saga_start = time.time()

        try:
            # Forward execution phase
            for step in self.steps:
                self._notify("on_step_start", self.saga_id, step, ctx)
                result = self._execute_step_with_retry(step, ctx, saga_execution_id)
                results.append(result)
                
                if result.status == StepStatus.SUCCESS:
                    self._notify("on_step_success", self.saga_id, result)
                    if isinstance(result.forward_output, dict):
                        ctx.update(result.forward_output)
                    ctx[step.name] = result.forward_output
                    completed.append((step, result))
                    logger.info(f"Step '{step.name}' completed in {result.duration:.3f}s")
                else:
                    self._notify("on_step_failure", self.saga_id, result)
                    logger.error(f"Step '{step.name}' failed after {result.retry_count} retries: {result.error}")
                    if step.critical:
                        raise result.error or SagaError(f"Step '{step.name}' failed")
        
        except BaseException as exc:
            logger.error(f"Saga execution failed at step '{step.name}', initiating compensation: {exc}")
            
            # Compensation phase (reverse order)
            compensation_results = self._compensate_steps(completed, ctx)
            results.extend(compensation_results)
        
        saga_duration = time.time() - saga_start
        success_count = sum(1 for r in results if r.status == StepStatus.SUCCESS)
        logger.info(f"Saga execution finished: {success_count}/{len(self.steps)} steps completed in {saga_duration:.3f}s")
        self._notify("on_saga_finish", self.saga_id, results, saga_duration)
        
        return results

    async def execute_async(self, context: Optional[Dict[str, Any]] = None, idempotency_key: Optional[str] = None) -> List[SagaStepResult]:
        """Execute saga asynchronously with automatic compensation on failure.
        
        Args:
            context: Initial execution context
            idempotency_key: Optional key to reuse idempotent step results
        
        Returns:
            List of SagaStepResult objects
        """
        ctx: Dict[str, Any] = context.copy() if context else {}
        saga_execution_id = idempotency_key or self.saga_id
        ctx["saga_id"] = saga_execution_id
        ctx["started_at"] = datetime.now(timezone.utc).isoformat()
        
        results: List[SagaStepResult] = []
        completed: List[tuple[SagaStep, SagaStepResult]] = []
        
        logger.info(f"Starting async saga execution [saga_id={self.saga_id}]")
        self._notify("on_saga_start", self.saga_id, ctx)
        saga_start = time.time()

        step = None
        try:
            # Forward execution phase
            for step in self.steps:
                self._notify("on_step_start", self.saga_id, step, ctx)
                result = await self._execute_step_async(step, ctx, saga_execution_id)
                results.append(result)
                
                if result.status == StepStatus.SUCCESS:
                    self._notify("on_step_success", self.saga_id, result)
                    if isinstance(result.forward_output, dict):
                        ctx.update(result.forward_output)
                    ctx[step.name] = result.forward_output
                    completed.append((step, result))
                    logger.info(f"Step '{step.name}' completed in {result.duration:.3f}s")
                else:
                    self._notify("on_step_failure", self.saga_id, result)
                    logger.error(f"Step '{step.name}' failed after {result.retry_count} retries: {result.error}")
                    if step.critical:
                        raise result.error or SagaError(f"Step '{step.name}' failed")
        
        except BaseException as exc:
            step_name = step.name if step else "unknown"
            logger.error(f"Saga execution failed at step '{step_name}', initiating compensation: {exc}")
            
            # Compensation phase (reverse order)
            compensation_results = await self._compensate_steps_async(completed, ctx)
            results.extend(compensation_results)
        
        saga_duration = time.time() - saga_start
        success_count = sum(1 for r in results if r.status == StepStatus.SUCCESS)
        logger.info(f"Async saga execution finished: {success_count}/{len(self.steps)} steps completed in {saga_duration:.3f}s")
        self._notify("on_saga_finish", self.saga_id, results, saga_duration)
        
        return results

    def _execute_step_with_retry(self, step: SagaStep, context: Dict[str, Any], execution_id: str) -> SagaStepResult:
        """Execute a single step with retry logic.
        
        Args:
            step: Step to execute
            context: Execution context
            execution_id: Idempotency scope key
        
        Returns:
            SagaStepResult with execution details
        """
        # Generate idempotency key
        idempotency_key = f"{execution_id}:{step.name}"
        
        # Check idempotency store
        if step.idempotent and idempotency_key in self._idempotency_store:
            logger.info(f"Step '{step.name}' already executed (idempotent), using cached result")
            return self._idempotency_store[idempotency_key]
        
        retry_count = 0
        last_error: Optional[Exception] = None
        
        while retry_count <= step.max_retries:
            start_time = time.time()
            
            try:
                if retry_count > 0:
                    delay = 1.0 * (2 ** (retry_count - 1))  # Exponential backoff
                    logger.info(f"Retrying step '{step.name}' after {delay}s (attempt {retry_count + 1}/{step.max_retries + 1})")
                    time.sleep(delay)
                
                output = None
                if step.timeout:
                    from concurrent.futures import ThreadPoolExecutor, TimeoutError as FutureTimeout
                    with ThreadPoolExecutor(max_workers=1) as executor:
                        future = executor.submit(step.forward, context)
                        output = future.result(timeout=step.timeout)
                else:
                    output = step.forward(context)
                end_time = time.time()
                
                result = SagaStepResult(
                    name=step.name,
                    status=StepStatus.SUCCESS,
                    forward_output=output,
                    start_time=start_time,
                    end_time=end_time,
                    retry_count=retry_count,
                    idempotency_key=idempotency_key,
                )
                
                # Store for idempotency
                if step.idempotent:
                    self._idempotency_store[idempotency_key] = result
                
                return result

            except Exception as exc:
                end_time = time.time()
                last_error = exc
                retry_count += 1
                
                if retry_count <= step.max_retries:
                    logger.warning(f"Step '{step.name}' failed, will retry: {exc}")
                else:
                    logger.error(f"Step '{step.name}' failed after {retry_count} attempts: {exc}")
        
        return SagaStepResult(
            name=step.name,
            status=StepStatus.FAILED,
            error=last_error,
            start_time=start_time,
            end_time=end_time,
            retry_count=retry_count - 1,
            idempotency_key=idempotency_key,
        )
    
    async def _execute_step_async(self, step: SagaStep, context: Dict[str, Any], execution_id: str) -> SagaStepResult:
        """Execute a single step asynchronously with retry logic.
        
        Args:
            step: Step to execute
            context: Execution context
            execution_id: Idempotency scope key
        
        Returns:
            SagaStepResult with execution details
        """
        # Generate idempotency key
        idempotency_key = f"{execution_id}:{step.name}"
        
        # Check idempotency store
        if step.idempotent and idempotency_key in self._idempotency_store:
            logger.info(f"Step '{step.name}' already executed (idempotent), using cached result")
            return self._idempotency_store[idempotency_key]
        
        retry_count = 0
        last_error: Optional[Exception] = None
        
        while retry_count <= step.max_retries:
            start_time = time.time()
            
            try:
                if retry_count > 0:
                    delay = 1.0 * (2 ** (retry_count - 1))
                    logger.info(f"Retrying step '{step.name}' after {delay}s (attempt {retry_count + 1}/{step.max_retries + 1})")
                    await asyncio.sleep(delay)
                
                output = None
                
                # Helper to run sync functions in executor
                async def _run_handler():
                    if inspect.iscoroutinefunction(step.forward):
                        return await step.forward(context)
                    else:
                        loop = asyncio.get_running_loop()
                        return await loop.run_in_executor(None, step.forward, context)
                
                if step.timeout:
                    output = await asyncio.wait_for(_run_handler(), timeout=step.timeout)
                else:
                    output = await _run_handler()
                
                end_time = time.time()
                
                result = SagaStepResult(
                    name=step.name,
                    status=StepStatus.SUCCESS,
                    forward_output=output,
                    start_time=start_time,
                    end_time=end_time,
                    retry_count=retry_count,
                    idempotency_key=idempotency_key,
                )
                
                if step.idempotent:
                    self._idempotency_store[idempotency_key] = result
                
                return result

            except asyncio.TimeoutError:
                last_error = TimeoutError(f"Step '{step.name}' timed out after {step.timeout}s")
                end_time = time.time()
                retry_count += 1
                logger.warning(f"Step '{step.name}' timed out")
            except Exception as exc:
                end_time = time.time()
                last_error = exc
                retry_count += 1
                
                if retry_count <= step.max_retries:
                    logger.warning(f"Step '{step.name}' failed, will retry: {exc}")
                else:
                    logger.error(f"Step '{step.name}' failed after {retry_count} attempts: {exc}")
        
        return SagaStepResult(
            name=step.name,
            status=StepStatus.FAILED,
            error=last_error,
            start_time=start_time,
            end_time=end_time,
            retry_count=retry_count - 1,
            idempotency_key=idempotency_key,
        )

    def _compensate_steps(self, completed: List[tuple[SagaStep, SagaStepResult]], context: Dict[str, Any]) -> List[SagaStepResult]:
        """Compensate completed steps in reverse order.
        
        Args:
            completed: List of completed steps and their results
            context: Execution context
        
        Returns:
            List of compensation results
        """
        compensation_results: List[SagaStepResult] = []
        
        for step, original_result in reversed(completed):
            start_time = time.time()
            self._notify("on_compensation_start", self.saga_id, step)
            
            try:
                logger.info(f"Compensating step '{step.name}'")
                rollback_output = step.rollback(context)
                end_time = time.time()
                
                compensation_results.append(
                    SagaStepResult(
                        name=step.name,
                        status=StepStatus.COMPENSATED,
                        rollback_output=rollback_output,
                        start_time=start_time,
                        end_time=end_time,
                        metadata={"original_output": original_result.forward_output},
                    )
                )
                logger.info(f"Step '{step.name}' compensated successfully")
            
            except Exception as rb_exc:
                end_time = time.time()
                logger.error(f"Compensation failed for step '{step.name}': {rb_exc}")
                compensation_results.append(
                    SagaStepResult(
                        name=step.name,
                        status=StepStatus.ROLLBACK_FAILED,
                        error=rb_exc,
                        start_time=start_time,
                        end_time=end_time,
                        metadata={"original_output": original_result.forward_output},
                    )
                )
        
        return compensation_results

    async def _compensate_steps_async(self, completed: List[tuple[SagaStep, SagaStepResult]], context: Dict[str, Any]) -> List[SagaStepResult]:
        """Compensate completed steps in reverse order asynchronously.
        
        Args:
            completed: List of completed steps and their results
            context: Execution context
        
        Returns:
            List of compensation results
        """
        compensation_results: List[SagaStepResult] = []
        
        for step, original_result in reversed(completed):
            start_time = time.time()
            self._notify("on_compensation_start", self.saga_id, step)
            
            try:
                logger.info(f"Compensating step '{step.name}'")
                
                if inspect.iscoroutinefunction(step.rollback):
                    rollback_output = await step.rollback(context)
                else:
                    loop = asyncio.get_running_loop()
                    rollback_output = await loop.run_in_executor(None, step.rollback, context)
                
                end_time = time.time()
                
                compensation_results.append(
                    SagaStepResult(
                        name=step.name,
                        status=StepStatus.COMPENSATED,
                        rollback_output=rollback_output,
                        start_time=start_time,
                        end_time=end_time,
                        metadata={"original_output": original_result.forward_output},
                    )
                )
                logger.info(f"Step '{step.name}' compensated successfully")
            
            except Exception as rb_exc:
                end_time = time.time()
                logger.error(f"Compensation failed for step '{step.name}': {rb_exc}")
                compensation_results.append(
                    SagaStepResult(
                        name=step.name,
                        status=StepStatus.ROLLBACK_FAILED,
                        error=rb_exc,
                        start_time=start_time,
                        end_time=end_time,
                        metadata={"original_output": original_result.forward_output},
                    )
                )
        
        return compensation_results
