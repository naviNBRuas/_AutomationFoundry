# Security Guardrails
Fail-fast guardrails for safety and security enforcement.

## Scope
- Register guardrails (predicates) evaluated against a context.
- Fail-fast evaluation halts on first failure.

## Versioning
- Semantic versioning; planned initial tag: `v0.1.0`.

## Usage
See `examples/sample_guardrails.py` for environment/risk checks.

## Status
- Minimal guardrail set implemented; extend with rate limits, signatures, and sandboxing next.

## Standalone Installation

```bash
pip install git+https://github.com/navinBRuas/_AutomationFoundry#subdirectory=security-guardrails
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
