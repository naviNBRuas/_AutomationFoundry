from __future__ import annotations

from typing import Protocol, Dict, Any, Optional, runtime_checkable


@runtime_checkable
class KeyValueStore(Protocol):
    """
    Protocol defining the interface for a key-value store.
    """

    def put(self, key: str, value: Any) -> None:  # pragma: no cover - protocol
        """
        Store a value associated with a key.

        Args:
            key: The key to associate the value with.
            value: The value to store.
        """
        ...

    def get(self, key: str) -> Optional[Any]:  # pragma: no cover - protocol
        """
        Retrieve a value by its key.

        Args:
            key: The key to retrieve the value for.

        Returns:
            The value associated with the key, or None if the key does not exist.
        """
        ...

    def delete(self, key: str) -> None:  # pragma: no cover - protocol
        """
        Delete a value by its key.
        If the key does not exist, this operation should be idempotent (no error).

        Args:
            key: The key to delete.
        """
        ...


class InMemoryStore:
    """
    A simple in-memory implementation of the KeyValueStore protocol.
    Useful for testing and lightweight state management.
    """

    def __init__(self) -> None:
        self._data: Dict[str, Any] = {}

    def put(self, key: str, value: Any) -> None:
        """
        Store a value in the internal dictionary.
        """
        self._data[key] = value

    def get(self, key: str) -> Optional[Any]:
        """
        Retrieve a value from the internal dictionary.
        """
        return self._data.get(key)

    def delete(self, key: str) -> None:
        """
        Remove a value from the internal dictionary.
        """
        self._data.pop(key, None)
