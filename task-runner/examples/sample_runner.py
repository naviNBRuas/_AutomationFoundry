import logging
import random
from task_runner import TaskRunner, Job

# Configure logging to see the runner's output
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)

def flaky_task():
    """A task that fails 50% of the time."""
    if random.random() < 0.5:
        raise ValueError("Random failure!")
    return "Success!"

def on_job_start(job: Job):
    print(f"--- Starting Job: {job.id} ---")

def on_job_failure(job: Job, error: BaseException):
    print(f"!!! Job {job.id} failed permanently: {error} !!!")

def main() -> None:
    runner = TaskRunner(
        on_job_start=on_job_start,
        on_job_failure=on_job_failure
    )

    # Job 1: Simple success
    runner.submit(Job(id="simple", fn=lambda: 100))

    # Job 2: Flaky task with retries
    runner.submit(Job(id="flaky", fn=flaky_task, max_retries=5))

    # Job 3: Always fails
    runner.submit(Job(id="doom", fn=lambda: 1 / 0, max_retries=2))

    print("Running jobs...")
    results = runner.run(stop_on_failure=False)

    print("\n--- Final Results ---")
    for result in results:
        status_icon = "✅" if result.status == "success" else "❌"
        print(f"{status_icon} {result.id}: {result.status} (Attempts: {result.attempt})")
        if result.error:
            print(f"   Error: {result.error}")
        if result.output:
            print(f"   Output: {result.output}")


if __name__ == "__main__":
    main()