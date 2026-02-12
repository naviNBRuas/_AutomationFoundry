# Connectors Library

Connector stubs for emitting events to stdout or HTTP endpoints.

## Features

- **Protocol Definition**: `Connector` protocol for type-safe implementations.
- **StdoutConnector**: Outputs JSON payloads to standard output (useful for logs/debugging).
- **HttpPostConnector**: Robust HTTP POST client with:
    - Custom Headers support.
    - Configurable timeouts.
    - Error handling (network errors, timeouts, serialization).
    - No external dependencies (uses standard library).

## Installation

```bash
pip install .
```

## Usage

```python
from connectors_library import StdoutConnector, HttpPostConnector, ConnectorError

# Simple stdout logging
StdoutConnector().send({"event": "login", "user_id": 123})

# HTTP Webhook
connector = HttpPostConnector(
    url="https://api.example.com/events",
    headers={"Authorization": "Bearer token"},
    timeout=5.0
)

try:
    connector.send({"event": "purchase", "amount": 99.99})
except ConnectorError as e:
    print(f"Failed to send event: {e}")
```

## Development

### Setup

Install the package with development dependencies:

```bash
pip install -e ".[dev]"
```

### Running Tests

Run the test suite using `unittest`:

```bash
python3 -m unittest discover tests
```

Or using `pytest` (if installed):

```bash
pytest
```

## Status

- [x] `Connector` Protocol
- [x] `StdoutConnector`
- [x] `HttpPostConnector` (Production ready)
- [ ] Queue integrations (RabbitMQ, Kafka) - Planned
- [ ] Chat integrations (Slack, Discord) - Planned

## Standalone Installation

```bash
pip install git+https://github.com/navinBRuas/_AutomationFoundry#subdirectory=connectors-library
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
