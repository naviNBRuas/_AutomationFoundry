# Human-in-the-Loop Gates
Controlled automation checkpoints with approvals, policy enforcement, and operator collaboration. Built to drop into existing workflows or run as a service, without coupling to other Automation-Foundry modules.

## Scope
- **Approvals & gates:** single-/multi-party approvals, quorum rules, delegation.
- **Policy enforcement:** OPA/policy-as-code hooks, context-aware risk scoring.
- **Interaction surfaces:** webhooks, chat/CLI prompts, dashboards (to be added).
- **Timeouts & escalations:** reminder cadences, auto-expiry, fallback behaviors.

## Versioning
- Semantic versioning per module. Planned initial tag: `v0.1.0`.
- Changelog will live in this directory.

## Integration patterns
- **Service:** run as an approval/gating service (HTTP/gRPC) callable from pipelines.
- **Embedded:** link a lightweight approver/gate library into workflows.
- **Git submodule:** vendor `human-in-the-loop-gates/` for tighter iteration with consumers.

## Contracts (to be detailed)
- Gate request schema (subject, risk, required approvers, expiry, metadata).
- Approval decision schema and webhook callbacks.
- Policy evaluation interface for custom gates.

## Roadmap
- Reference gate flows (two-person rule, break-glass, quorum-based approvals).
- Pluggable identity and audit backends.
- UI/UX stubs for operator interaction.

## Status
- Minimal in-memory gate manager with quorum logic included (see `src/` and `examples/sample_gate.py`).
- Policies and integrations (OPA, identity, UI) will be layered on next.

## Standalone Installation

```bash
pip install git+https://github.com/navinBRuas/_AutomationFoundry#subdirectory=human-in-the-loop-gates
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
