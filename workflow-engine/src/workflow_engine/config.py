"""Configuration management for workflow engine."""
from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Optional


@dataclass
class WorkflowEngineConfig:
    """Enterprise-grade configuration for workflow engine.
    
    Attributes:
        max_concurrent_tasks: Maximum number of tasks to run concurrently
        default_task_timeout: Default timeout for tasks in seconds
        default_max_retries: Default number of retries for failed tasks
        default_retry_delay: Default delay between retries in seconds
        enable_metrics: Enable metrics collection
        log_level: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
    """
    
    max_concurrent_tasks: int = 10
    default_task_timeout: Optional[float] = 300.0  # 5 minutes
    default_max_retries: int = 3
    default_retry_delay: float = 1.0
    enable_metrics: bool = True
    log_level: str = "INFO"
    
    @classmethod
    def from_env(cls) -> WorkflowEngineConfig:
        """Load configuration from environment variables.
        
        Returns:
            WorkflowEngineConfig instance populated from environment
        """
        return cls(
            max_concurrent_tasks=int(os.getenv("WORKFLOW_MAX_CONCURRENT", "10")),
            default_task_timeout=float(os.getenv("WORKFLOW_TASK_TIMEOUT", "300.0")) if os.getenv("WORKFLOW_TASK_TIMEOUT") else None,
            default_max_retries=int(os.getenv("WORKFLOW_MAX_RETRIES", "3")),
            default_retry_delay=float(os.getenv("WORKFLOW_RETRY_DELAY", "1.0")),
            enable_metrics=os.getenv("WORKFLOW_ENABLE_METRICS", "true").lower() == "true",
            log_level=os.getenv("WORKFLOW_LOG_LEVEL", "INFO").upper(),
        )
    
    def validate(self) -> None:
        """Validate configuration values.
        
        Raises:
            ValueError: If configuration values are invalid
        """
        if self.max_concurrent_tasks < 1:
            raise ValueError("max_concurrent_tasks must be at least 1")
        if self.default_task_timeout is not None and self.default_task_timeout <= 0:
            raise ValueError("default_task_timeout must be positive")
        if self.default_max_retries < 0:
            raise ValueError("default_max_retries must be non-negative")
        if self.default_retry_delay < 0:
            raise ValueError("default_retry_delay must be non-negative")
        if self.log_level not in ("DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"):
            raise ValueError(f"Invalid log_level: {self.log_level}")
