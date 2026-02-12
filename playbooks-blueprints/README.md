# Playbooks & Blueprints
Reference automation patterns and runnable examples.

## Contents
- `blueprints/` — Production-ready YAML playbooks for common flows (deployments, migrations, incident triage).
- `schemas/` — JSON Schema definitions (`blueprint-v1.json`) enforcing structural correctness.
- `scripts/` — Tooling for validation and execution.

## Blueprints
- `deploy-canary.yaml` — Progressive canary rollout with automated health checks, configurable traffic splitting, and rollback triggers.
- `db-migration-safe.yaml` — robust database migration workflow with preflight checks, backups, versioned migration, and automated rollback on failure.
- `incident-auto-triage.yaml` — Automated incident response flow including ingestion, classification, enrichment, paging, and ticketing.

## Schema
Blueprints follow the `automation.foundry/v1alpha1` specification.
Key fields:
- `apiVersion` & `kind`: Resource identification.
- `metadata`: Name, version, description, and tags.
- `spec.inputs`: Typed input parameters required for execution.
- `spec.steps`: Ordered list of actions with timeouts, failure handling (`abort`, `rollback`, `continue`), and conditions.
- `spec.rollback`: Defined action to reverse changes if critical steps fail.

## Usage

### Validation
Ensure all blueprints are valid against the schema:

```bash
# Install dependencies
pip install -r scripts/requirements.txt

# Run validation
python scripts/validate_blueprints.py
```

## Status
- **Stable**: Blueprints are fully defined, schema-validated, and ready for integration with execution engines.

## Standalone Installation

```bash
pip install git+https://github.com/navinBRuas/_AutomationFoundry#subdirectory=playbooks-blueprints
```

## Usage
See the sections above and `blueprints/` for runnable examples.

## Configuration
No mandatory configuration. Optional settings are documented in the package code and examples.

## Version
`0.1.0` (see `VERSION.md`)

## Changelog
See `CHANGELOG.md`.

## License
MIT License. See repo root `LICENSE`.
