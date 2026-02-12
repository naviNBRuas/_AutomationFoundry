# Task Runner

Lightweight, robust FIFO job runner with retries, logging, and lifecycle callbacks.

## Features

- **FIFO Execution**: Jobs are executed in the order they are submitted.
- **Stop-on-Failure**: Optionally stop processing remaining jobs if a job fails (after retries).
- **Retry Logic**: Configurable retry attempts per job.
- **Callbacks**: Hooks for monitoring job lifecycle (`on_job_start`, `on_job_success`, `on_job_failure`).
- **Type Safe**: Fully typed and checked with `mypy`.

## Installation

```bash
pip install task-runner
```

## Usage

```python
from task_runner import TaskRunner, Job

def my_task():
    return "Task completed"

def on_success(job, result):
    print(f"Job {job.id} finished with result: {result}")

# Initialize runner with callbacks
runner = TaskRunner(on_job_success=on_success)

# Submit jobs
runner.submit(Job(id="job-1", fn=my_task))
runner.submit(Job(id="job-2", fn=lambda: 1/0, max_retries=3)) # Will retry 3 times

# Run jobs
results = runner.run(stop_on_failure=True)

for res in results:
    print(f"ID: {res.id}, Status: {res.status}, Attempt: {res.attempt}")
```

## Development

1.  Create a virtual environment:
    ```bash
    python -m venv venv
    source venv/bin/activate
    ```
2.  Install dependencies:
    ```bash
    pip install -e .[dev]
    ```
3.  Run tests:
    ```bash
    pytest
    ```

## Standalone Installation

```bash
pip install git+https://github.com/navinBRuas/_AutomationFoundry#subdirectory=task-runner
```

## Usage
See the sections above and `examples/` for usage patterns.

## Configuration
No mandatory configuration. Optional settings are documented in the package code and examples.

## Version
`0.1.0` (see `VERSION.md`)

## Changelog
See `CHANGELOG.md`.

## License
MIT License. See repo root `LICENSE`.