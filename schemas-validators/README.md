# Schemas & Validators
Canonical schemas and lightweight validators for Automation-Foundry contracts.

## Contents
- `schemas/workflow-definition.json` — JSON Schema for workflow definitions (tasks, dependencies).
- `validator.py` — minimal key-presence validator for workflows.
- `examples/sample_validate_workflow.py` — loading and validating a schema file.

## Versioning
- Semantic versioning; planned initial tag: `v0.1.0`.

## Status
- Minimal schema + validator; expand with full JSON Schema validation and additional contracts next.

## Standalone Installation

```bash
pip install git+https://github.com/navinBRuas/_AutomationFoundry#subdirectory=schemas-validators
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
