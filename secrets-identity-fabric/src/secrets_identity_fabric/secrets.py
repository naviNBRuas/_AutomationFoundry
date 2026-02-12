from __future__ import annotations

import threading
from typing import Dict, Optional

from .interfaces import SecretStore as ISecretStore


class SecretNotFound(Exception):
    pass


class InMemorySecretStore(ISecretStore):
    """Simple secret store for demos/tests. Thread-safe."""

    def __init__(self) -> None:
        self._data: Dict[str, str] = {}
        self._lock = threading.RLock()

    def put(self, key: str, value: str) -> None:
        with self._lock:
            self._data[key] = value

    def get(self, key: str) -> str:
        with self._lock:
            if key not in self._data:
                raise SecretNotFound(key)
            return self._data[key]

    def delete(self, key: str) -> None:
        with self._lock:
            self._data.pop(key, None)
