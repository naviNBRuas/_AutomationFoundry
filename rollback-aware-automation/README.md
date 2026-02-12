# Rollback-Aware Automation

Failure-safe automation with reversibility and compensating actions. Intended to integrate as a standalone module or alongside other Automation-Foundry layers without hidden dependencies.

## Features

- **Saga Orchestration**: Execute sequences of steps with automatic rollback on failure.
- **Async & Sync Support**: Native `asyncio` support with `execute_async`, plus seamless mixing of sync and async handlers.
- **Robust Error Handling**: Automatic retries with exponential backoff, timeout enforcement, and "critical" step designations.
- **Idempotency**: Built-in idempotency key support to prevent double-execution of steps.
- **Telemetry**: Observer pattern for deep visibility into saga execution, steps, and compensations.
- **Zero External Dependencies**: Pure Python implementation (standard library only).

## Usage

### Basic Synchronous Saga

```python
from rollback_aware_automation.saga import Saga, SagaStep

def create_resource(ctx):
    # Logic to create resource
    return {"resource_id": "123"}

def delete_resource(ctx):
    # Compensation logic
    print(f"Rolling back resource {ctx.get('resource_id')}")

saga = Saga([
    SagaStep(
        name="create_resource",
        forward=create_resource,
        rollback=delete_resource,
        max_retries=3
    )
])

results = saga.execute(context={"env": "prod"})
```

### Async Saga

```python
import asyncio
from rollback_aware_automation.saga import Saga, SagaStep

async def async_process(ctx):
    await asyncio.sleep(1)
    return {"processed": True}

async def async_rollback(ctx):
    await asyncio.sleep(0.5)

saga = Saga([
    SagaStep("async_step", async_process, async_rollback)
])

# Run asynchronously
results = await saga.execute_async()
```

### Telemetry (Observers)

```python
from rollback_aware_automation.saga import SagaObserver

class AuditLogger(SagaObserver):
    def on_step_failure(self, saga_id, result):
        print(f"ALERT: Step {result.name} failed! Error: {result.error}")
    
    # ... implement other methods as needed

saga = Saga(steps)
saga.add_observer(AuditLogger())
```

## Scope
- **Execution model:** sagas, compensating transactions, and checkpointing.
- **Policies:** rollback triggers, partial failure handling, idempotent compensation.
- **Safety:** guardrails for irreversible actions, dry-run and preview modes.
- **Telemetry:** decision logs for forward/rollback paths with audit artifacts.

## Versioning
- Semantic versioning per module. Current: `v0.1.0`.
- Changelog maintained within this directory.

## Integration patterns
- **Library:** embed rollback orchestration into services or CLIs.
- **Service:** run as a controller coordinating compensations across systems.
- **Git submodule:** vendor `rollback-aware-automation/` to co-develop alongside consumers.

## Roadmap
- Reference saga DSL and validator.
- Pluggable state store and idempotency registry (Redis, Postgres).
- Policy packs for common rollback patterns (infrastructure changes, data migrations).

## Status
- **Production Ready Core**: Stable Saga runner with async/sync support, retries, and compensation.
- **Interfaces**: Telemetry hooks (Observers) and Idempotency keys are implemented.

## Standalone Installation

```bash
pip install git+https://github.com/navinBRuas/_AutomationFoundry#subdirectory=rollback-aware-automation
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