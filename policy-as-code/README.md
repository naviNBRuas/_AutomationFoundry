# Policy-as-Code

A lightweight, production-ready policy evaluation toolkit for automation systems.
Designed to be embedded in gates, workflows, and routers, providing robust "Deny-by-Default" semantics and audit-ready decision logging.

## Features

- **Deny-by-Default**: Secure default behavior ensures access is denied unless explicitly allowed by rules.
- **Fail-Safe Error Handling**: Configurable error handling (fail-closed by default) protects against rule execution failures.
- **Short-Circuit Evaluation**: Optimizes performance by stopping at the first denial.
- **Rich Decision Metadata**: Decisions include boolean status, human-readable reasons, and structured metadata.
- **Type-Safe**: Fully typed and tested.

## Installation

```bash
pip install policy-as-code
```

## Usage

### Basic Example

```python
from policy_as_code import PolicyEngine, Decision

def deny_weekends(ctx: dict) -> Decision:
    is_weekend = ctx.get("is_weekend", False)
    return Decision(allow=not is_weekend, reason="No changes on weekends")

def require_owner(ctx: dict) -> Decision:
    has_owner = bool(ctx.get("owner"))
    return Decision(allow=has_owner, reason="Owner required")

# Initialize engine (Secure by default: default_allow=False)
engine = PolicyEngine()
engine.add_rule(deny_weekends)
engine.add_rule(require_owner)

# Evaluate
context = {"is_weekend": False, "owner": "alice"}
decision = engine.evaluate(context)

if decision.allow:
    print(f"Allowed: {decision.reason}")
else:
    print(f"Denied: {decision.reason}")
```

### Configuration

The `PolicyEngine` can be configured for different needs:

```python
# Default Secure Mode (Recommended)
# - No rules = Deny
# - Rule Error = Deny (Fail Closed)
engine = PolicyEngine(default_allow=False, on_error="fail")

# Permissive Mode (Development/Audit)
# - No rules = Allow
# - Rule Error = Raise Exception (Debug)
engine = PolicyEngine(default_allow=True, on_error="raise")
```

## Architecture

- **Rule**: A callable that accepts a context `dict` and returns a `Decision`.
- **PolicyEngine**: Aggregates rules using a "Deny-Overrides" strategy.
    1.  If *any* rule returns `allow=False`, the result is **Deny**.
    2.  If a rule crashes and `on_error="fail"`, the result is **Deny**.
    3.  If all rules pass (or are neutral/skipped), the result is **Allow**.
    4.  If no rules are present, the result is `default_allow`.

## Development

```bash
# Install dependencies
pip install -e .[dev]

# Run tests
pytest

# Type check
mypy src
```

## Standalone Installation

```bash
pip install git+https://github.com/navinBRuas/_AutomationFoundry#subdirectory=policy-as-code
```

## Usage
See the sections above and `examples/` for usage patterns.

## Configuration
See the Configuration section above for `PolicyEngine` settings.

## Version
`0.1.0` (see `VERSION.md`)

## Changelog
See `CHANGELOG.md`.

## License
MIT License. See repo root `LICENSE`.
