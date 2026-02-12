# Observability Pack
Lightweight tracing, metrics, and event logging helpers for automation modules.

## Scope
- In-process tracer collecting spans with attributes.
- Simple counters via `Meter`.
- Pluggable event logger that forwards dict events to a sink (stdout, queue, etc.).

## Versioning
- Semantic versioning; planned initial tag: `v0.1.0`.

## Usage
See `examples/sample_observability.py` for spans, counters, and event emission.

## Status
- Minimal tracer/meter/logger implemented; ready to integrate with other modules.

## Standalone Installation

```bash
pip install git+https://github.com/navinBRuas/_AutomationFoundry#subdirectory=observability-pack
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
