import pytest
from persistence_adapters import KeyValueStore, InMemoryStore


def test_in_memory_store_implements_protocol():
    store = InMemoryStore()
    assert isinstance(store, KeyValueStore)


def test_put_get():
    store = InMemoryStore()
    store.put("key1", "value1")
    assert store.get("key1") == "value1"


def test_get_non_existent():
    store = InMemoryStore()
    assert store.get("non_existent") is None


def test_put_overwrite():
    store = InMemoryStore()
    store.put("key1", "value1")
    store.put("key1", "value2")
    assert store.get("key1") == "value2"


def test_delete():
    store = InMemoryStore()
    store.put("key1", "value1")
    store.delete("key1")
    assert store.get("key1") is None


def test_delete_non_existent():
    store = InMemoryStore()
    # Should not raise an error
    store.delete("non_existent")
