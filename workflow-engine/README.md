# Workflow Engine
Declarative, stateful workflows that power long-running automation with deterministic state management, retries, scheduling, and observability. Designed to be embedded as a library, deployed as a service, or vendored as a Git submodule without pulling in other Automation-Foundry projects.

## Scope
- **State models:** DAGs, state machines, and step functions with explicit transitions.
- **Execution:** workers/runners, schedulers, timers, retries with backoff, idempotency keys.
- **Storage:** pluggable persistence (e.g., SQL/NoSQL), durable execution logs.
- **Introspection:** traces, metrics, and structured event streams for auditability.

## Versioning
- Semantic versioning per module. Planned initial tag: `v0.1.0`.
- Changelogs live alongside releases in this directory.

## Integration patterns
- **Library embedding:** import the engine into services to orchestrate tasks locally.
- **Service deployment:** run as a standalone workflow service with gRPC/HTTP contracts.
- **Git submodule:** vendor `workflow-engine/` into a parent repo to keep sources aligned with your infra.

## Contracts (to be detailed)
- Workflow definition schema (YAML/JSON) for DAGs and state machines.
- Task handler interface (register/dispatch/ack/retry).
- Event hooks for telemetry (emit traces/metrics/audit events).

## Roadmap
- Reference workflow DSL and validation.
- Pluggable persistence adapters (SQL + object storage for payloads).
- Built-in retries, compensation, and timeout policies.
- Observability pack: OpenTelemetry traces + metrics + structured events.

## Status
- Minimal in-memory engine included (see `src/` and `examples/sample_workflow.py`).
- Interfaces are intentionally small and will grow as contracts are finalized.

## Quick Start

```python
import time
from workflow_engine import Task, make_workflow, WorkflowEngine, WorkflowEngineConfig

# 1. Define tasks
def heavy_task(ctx):
    time.sleep(1)
    return "done"

# 2. Create workflow
workflow = make_workflow([
    Task("task_1", heavy_task),
    Task("task_2", heavy_task),
    Task("task_3", heavy_task),
])

# 3. Configure engine (e.g., allow 3 tasks to run in parallel)
config = WorkflowEngineConfig(max_concurrent_tasks=3)
engine = WorkflowEngine(workflow, config=config)

# 4. Run
results = engine.run()
for res in results:
    print(f"Task {res.task_id}: {res.status}")
```

## Standalone Installation

```bash
pip install git+https://github.com/navinBRuas/_AutomationFoundry#subdirectory=workflow-engine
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
