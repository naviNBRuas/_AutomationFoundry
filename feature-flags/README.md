# Feature Flags

Feature flag evaluation with condition-based rules, toggle overrides, and percentage-based rollouts.

## Features

- **Dynamic Flags**: Define flags with predicate conditions based on a context (e.g., user attributes).
- **Toggle Overrides**: Manually force flags ON or OFF for emergency stops or manual control.
- **Percentage Rollouts**: deterministic rollout strategy (e.g., "Enable for 20% of users") using hashing.
- **Thread-safe**: `FlagStore` is safe for concurrent use.

## Usage

### Basic Example

```python
from feature_flags import FlagStore, Flag, Toggle, PercentageRollout

store = FlagStore()

# 1. Define a Dynamic Flag
# Enable 'beta-feature' if user is an admin
store.add_flag(Flag(
    name="beta-feature",
    condition=lambda ctx: ctx.get("role") == "admin"
))

# 2. Percentage Rollout
# Enable 'new-ui' for 50% of users, sticky by 'user_id'
store.add_flag(Flag(
    name="new-ui",
    condition=PercentageRollout(percentage=50.0, stickiness_key="user_id")
))

# 3. Evaluate
ctx = {"user_id": "123", "role": "user"}
result = store.evaluate("new-ui", ctx)
if result.enabled:
    print("New UI enabled!")
else:
    print("Old UI active.")

# 4. Emergency Override (Toggle)
# Force 'beta-feature' OFF for everyone
store.set_toggle(Toggle(name="beta-feature", enabled=False))
```

## Installation

(Assuming this is a local package for now)

```bash
pip install .
```

## Development

Run tests:

```bash
pytest
```

## Status
- Core FlagStore implemented.
- Validation and Error Handling added.
- Percentage Rollouts implemented.
- Thread-safety verified.

## Standalone Installation

```bash
pip install git+https://github.com/navinBRuas/_AutomationFoundry#subdirectory=feature-flags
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