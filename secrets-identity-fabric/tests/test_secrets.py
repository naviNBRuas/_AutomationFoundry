import pytest
import threading
from secrets_identity_fabric.secrets import InMemorySecretStore, SecretNotFound

def test_put_get_secret():
    store = InMemorySecretStore()
    store.put("api/key", "12345")
    assert store.get("api/key") == "12345"

def test_get_non_existent_secret_raises():
    store = InMemorySecretStore()
    with pytest.raises(SecretNotFound):
        store.get("missing")

def test_delete_secret():
    store = InMemorySecretStore()
    store.put("temp", "val")
    store.delete("temp")
    with pytest.raises(SecretNotFound):
        store.get("temp")

def test_delete_non_existent_is_noop():
    store = InMemorySecretStore()
    # Should not raise
    store.delete("nothing")

def test_concurrency():
    store = InMemorySecretStore()
    
    def worker():
        for i in range(100):
            store.put(f"key-{i}", f"val-{i}")
            val = store.get(f"key-{i}")
            assert val == f"val-{i}"
    
    threads = [threading.Thread(target=worker) for _ in range(10)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
        
    assert store.get("key-99") == "val-99"
