# Audit-First Automation
Traceability and compliance by design. Provides auditable artifacts, attestations, and evidence pipelines that can be consumed standalone or combined with other Automation-Foundry modules.

## Scope
- **Evidence capture:** structured audit logs, event provenance, signatures/attestations.
- **Compliance hooks:** policy checks, separation of duties signals, immutable storage options.
- **Observability:** correlation IDs, trace/span export, tamper-evident trails.
- **Data lifecycle:** retention, redaction, and export pipelines.

## Versioning
- Semantic versioning per module. Planned initial tag: `v0.1.0`.
- Changelog maintained inside this directory.

## Integration patterns
- **Library:** embed audit emitters and evidence builders into services.
- **Sidecar/service:** run as an audit collector/forwarder with sinks (e.g., SIEM, object storage, ledger).
- **Git submodule:** vendor `audit-first-automation/` to co-develop alongside consumers.

## Contracts (to be detailed)
- Audit event envelope schema (actor, action, subject, context, outcome, signatures).
- Evidence pipeline configuration (sources, transforms, sinks).
- Attestation interface for signing and verification.

## Roadmap
- Canonical audit event schema and validators.
- Pluggable sinks (cloud storage, SIEM, ledger) with integrity checks.
- Attestation toolkit (sign/verify) and correlation helpers.

## Status
- Minimal audit logger with stdout/JSONL sinks included (see `src/` and `examples/sample_audit.py`).
- Evidence pipelines and schema validators will be layered on next.

## Standalone Installation

```bash
pip install git+https://github.com/navinBRuas/_AutomationFoundry#subdirectory=audit-first-automation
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
