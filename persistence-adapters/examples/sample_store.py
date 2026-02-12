from persistence_adapters import InMemoryStore


def main() -> None:
    store = InMemoryStore()
    store.put("key", {"value": 1})
    print("stored:", store.get("key"))
    store.delete("key")
    print("after delete:", store.get("key"))


if __name__ == "__main__":
    main()
