# Simulation Toolkit
Dry-run and simulation harness for workflows, sagas, and pipelines.

## Scope
- Sequential simulation of callable steps with captured results.
- Stops on failure, reporting the failing step and output/error.

## Versioning
- Semantic versioning; planned initial tag: `v0.1.0`.

## Usage
See `examples/sample_simulation.py` for running a simulated pipeline.

## Status
- Minimal simulator implemented; extend with determinism controls and replay traces next.

## Standalone Installation

```bash
pip install git+https://github.com/navinBRuas/_AutomationFoundry#subdirectory=simulation-toolkit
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
