# Secrets & Identity Fabric
Lightweight secret store and short-lived credential issuing for automation workloads.

## Scope
- In-memory secret store (demo/dev) with put/get/delete.
- Ephemeral credential issuing and validation with TTLs.

## Versioning
- Semantic versioning; planned initial tag: `v0.1.0`.

## Usage
See `examples/sample_secrets_identity.py` for fetching a secret and issuing a credential.

## Status
- Minimal secret store and credential issuer/validator implemented; plug real backends next.

## Standalone Installation

```bash
pip install git+https://github.com/navinBRuas/_AutomationFoundry#subdirectory=secrets-identity-fabric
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
