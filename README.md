# _AutomationFoundry

Foundational automation building blocks organized as independently consumable packages.

## Overview

`_AutomationFoundry` is a domain repository of reusable automation components (engines, control layers, policy helpers, integration adapters, and developer tooling). Every package is intended to be used on its own or composed with others.

## Packages

- [`audit-first-automation`](./audit-first-automation/)
- [`connectors-library`](./connectors-library/)
- [`devex-cli`](./devex-cli/)
- [`event-driven-automation`](./event-driven-automation/)
- [`feature-flags`](./feature-flags/)
- [`human-in-the-loop-gates`](./human-in-the-loop-gates/)
- [`observability-pack`](./observability-pack/)
- [`persistence-adapters`](./persistence-adapters/)
- [`playbooks-blueprints`](./playbooks-blueprints/)
- [`policy-as-code`](./policy-as-code/)
- [`reference-ui-stubs`](./reference-ui-stubs/)
- [`rollback-aware-automation`](./rollback-aware-automation/)
- [`schemas-validators`](./schemas-validators/)
- [`secrets-identity-fabric`](./secrets-identity-fabric/)
- [`security-guardrails`](./security-guardrails/)
- [`simulation-toolkit`](./simulation-toolkit/)
- [`task-runner`](./task-runner/)
- [`workflow-engine`](./workflow-engine/)

## Installation

### Option A: consume the whole repository

```bash
git submodule add https://github.com/navinBRuas/_AutomationFoundry.git vendor/automation-foundry
```

### Option B: install a single package

```bash
pip install git+https://github.com/navinBRuas/_AutomationFoundry#subdirectory=workflow-engine
pip install git+https://github.com/navinBRuas/_AutomationFoundry#subdirectory=policy-as-code
```

## Usage

1. Pick the package you need.
2. Follow that package's `README.md` for API, configuration, and examples.
3. Compose multiple packages only through explicit interfaces.

## Development

- Keep package boundaries independent.
- Run tests and lint checks from the target package directory.
- Update package-level docs and changelogs with behavior changes.

## Governance & docs

- [GOVERNANCE.md](./GOVERNANCE.md)
- [SECURITY.md](./SECURITY.md)
- [SUPPORT.md](./SUPPORT.md)
- [CODE_OF_CONDUCT.md](./CODE_OF_CONDUCT.md)

## Version

`0.1.0`

## License

See [LICENSE](./LICENSE).
