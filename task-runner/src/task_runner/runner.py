from __future__ import annotations

import logging
from collections import deque
from typing import Any, Callable, Deque, List, Optional

from .models import Job, JobResult

logger = logging.getLogger(__name__)


class TaskRunner:
    """
    Simple FIFO runner with stop-on-failure semantics, retry logic, and callbacks.
    """

    def __init__(
        self,
        on_job_start: Optional[Callable[[Job], None]] = None,
        on_job_success: Optional[Callable[[Job, Any], None]] = None,
        on_job_failure: Optional[Callable[[Job, BaseException], None]] = None,
    ) -> None:
        self.queue: Deque[Job] = deque()
        self.on_job_start = on_job_start
        self.on_job_success = on_job_success
        self.on_job_failure = on_job_failure

    def submit(self, job: Job) -> None:
        """Enqueue a job for execution."""
        logger.debug(f"Submitting job {job.id}")
        self.queue.append(job)

    def run(self, stop_on_failure: bool = True) -> List[JobResult]:
        """
        Process the queue.
        
        Args:
            stop_on_failure: If True, stops processing remaining jobs after a failure 
                             (once retries are exhausted).
        """
        results: List[JobResult] = []
        logger.info(f"Starting execution of {len(self.queue)} jobs.")

        while self.queue:
            job = self.queue.popleft()
            
            # Execute job with retries
            attempt = 0
            success = False
            output = None
            error: Optional[BaseException] = None

            while attempt <= job.max_retries:
                attempt += 1
                logger.debug(f"Starting job {job.id} (attempt {attempt}/{job.max_retries + 1})")
                
                if self.on_job_start:
                    try:
                        self.on_job_start(job)
                    except Exception:
                        logger.exception(f"Error in on_job_start callback for job {job.id}")

                try:
                    output = job.fn()
                    success = True
                    logger.info(f"Job {job.id} succeeded on attempt {attempt}")
                    if self.on_job_success:
                        try:
                            self.on_job_success(job, output)
                        except Exception:
                            logger.exception(f"Error in on_job_success callback for job {job.id}")
                    break  # Success, exit retry loop
                
                except Exception as exc:
                    error = exc
                    logger.warning(f"Job {job.id} failed on attempt {attempt}: {exc}")
                    if attempt <= job.max_retries:
                        logger.info(f"Retrying job {job.id}...")
                    else:
                        logger.error(f"Job {job.id} failed permanently after {attempt} attempts.")
                        if self.on_job_failure:
                            try:
                                self.on_job_failure(job, exc)
                            except Exception:
                                logger.exception(f"Error in on_job_failure callback for job {job.id}")

            if success:
                results.append(JobResult(id=job.id, status="success", output=output, attempt=attempt))
            else:
                results.append(JobResult(id=job.id, status="failed", error=error, attempt=attempt))
                if stop_on_failure:
                    logger.info("Stopping execution due to failure.")
                    break

        return results
