# DevEx CLI
Developer experience CLI for Automation-Foundry.

## Commands
- `afoundry list` — list available modules.
- `afoundry validate <file>` — validate a YAML file (useful for schemas/playbooks).

## Install (editable)
```bash
pip install -e .
```

## Usage
```bash
afoundry list
afountdary validate ../playbooks-blueprints/blueprints/deploy-canary.yaml
```

## Status
- Minimal CLI implemented; extend with scaffolding, schema validation, and local runners next.

## Standalone Installation

```bash
pip install git+https://github.com/navinBRuas/_AutomationFoundry#subdirectory=devex-cli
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
