from policy_as_code import PolicyEngine, Decision


def deny_weekends(ctx: dict) -> Decision:
    return Decision(allow=not ctx.get("is_weekend", False), reason="no changes on weekends")


def require_owner(ctx: dict) -> Decision:
    return Decision(allow=bool(ctx.get("owner")), reason="owner required")


def main() -> None:
    engine = PolicyEngine()
    engine.add_rule(deny_weekends)
    engine.add_rule(require_owner)

    print(engine.evaluate({"is_weekend": True, "owner": "alice"}))
    print(engine.evaluate({"is_weekend": False, "owner": "alice"}))


if __name__ == "__main__":
    main()
