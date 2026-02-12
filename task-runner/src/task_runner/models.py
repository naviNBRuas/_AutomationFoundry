from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Optional


@dataclass
class JobResult:
    id: str
    status: str
    output: Any = None
    error: Optional[BaseException] = None
    attempt: int = 1


@dataclass
class Job:
    id: str
    fn: Callable[[], Any]
    max_retries: int = 0
    metadata: dict[str, Any] = field(default_factory=dict)
