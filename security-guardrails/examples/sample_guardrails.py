from security_guardrails import GuardrailSet, RailOutcome


def block_prod_without_approval(ctx: dict) -> RailOutcome:
    if ctx.get("env") == "prod" and not ctx.get("approved"):
        return RailOutcome(name="prod-approval", passed=False, reason="prod requires approval")
    return RailOutcome(name="prod-approval", passed=True, reason="ok")


def block_high_risk(ctx: dict) -> RailOutcome:
    if ctx.get("risk") == "high":
        return RailOutcome(name="risk-check", passed=False, reason="high risk blocked")
    return RailOutcome(name="risk-check", passed=True, reason="ok")


def main() -> None:
    rails = GuardrailSet()
    rails.add(block_prod_without_approval)
    rails.add(block_high_risk)

    print(rails.evaluate({"env": "prod", "approved": False, "risk": "low"}))
    print(rails.evaluate({"env": "staging", "risk": "high"}))


if __name__ == "__main__":
    main()
