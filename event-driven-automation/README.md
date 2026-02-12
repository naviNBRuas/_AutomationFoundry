# Event-Driven Automation
Reactive automation pipelines triggered by events, signals, and webhooks. Built to be consumed standalone or as part of the broader Automation-Foundry stack without tight coupling.

## Scope
- **Ingestion:** webhooks, message queues, pub/sub topics, change data capture (CDC), timers.
- **Routing:** rules-based and content-based routing, fan-out/fan-in, enrichment hooks.
- **Processing:** composable steps, concurrency controls, dead-letter handling, backpressure strategies.
- **Observability:** event traces, metrics, replay support, and structured logging.

## Versioning
- Semantic versioning per module. Planned initial tag: `v0.1.0`.
- Changelog will be maintained within this directory.

## Integration patterns
- **Sidecar/service:** deploy as an event router/processor service exposing HTTP/gRPC.
- **Embedded runtime:** link the processing core into services needing inline event handling.
- **Git submodule:** vendor `event-driven-automation/` into parent repositories to track sources closely.

## Contracts (to be detailed)
- Event envelope schema (id, source, type, subject, payload, metadata).
- Trigger/route definition format (YAML/JSON) with predicates and actions.
- Handler interface for step functions and enrichment plugins.

## Roadmap
- Pluggable transports (Kafka/NATS/SQS/HTTP) and retry/backoff policies.
- Rule engine for routing with policy-as-code hooks.
- Replay tooling and deterministic ordering options.

## Status
- Minimal in-memory router included (see `src/` and `examples/sample_router.py`).
- Contracts will harden as event envelope schemas and transports are finalized.

## Standalone Installation

```bash
pip install git+https://github.com/navinBRuas/_AutomationFoundry#subdirectory=event-driven-automation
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
