from typing import Any, Dict
from security_guardrails.guardrails import GuardrailSet, RailOutcome

def test_guardrail_pass() -> None:
    def pass_rail(ctx: Dict[str, Any]) -> RailOutcome:
        return RailOutcome("pass", True, "ok")
    
    rails = GuardrailSet()
    rails.add(pass_rail)
    outcomes = rails.evaluate({})
    
    assert len(outcomes) == 1
    assert outcomes[0].passed
    assert outcomes[0].name == "pass"

def test_guardrail_fail_fast() -> None:
    def pass_rail(ctx: Dict[str, Any]) -> RailOutcome:
        return RailOutcome("pass", True, "ok")
    
    def fail_rail(ctx: Dict[str, Any]) -> RailOutcome:
        return RailOutcome("fail", False, "blocked")
    
    def never_run_rail(ctx: Dict[str, Any]) -> RailOutcome:
        return RailOutcome("skip", True, "should not run")
    
    rails = GuardrailSet()
    rails.add(pass_rail)
    rails.add(fail_rail)
    rails.add(never_run_rail)
    
    outcomes = rails.evaluate({})
    
    assert len(outcomes) == 2
    assert outcomes[0].passed
    assert not outcomes[1].passed
    assert outcomes[1].name == "fail"

def test_guardrail_context() -> None:
    def context_rail(ctx: Dict[str, Any]) -> RailOutcome:
        if ctx.get("value") == 1:
            return RailOutcome("ctx", True, "ok")
        return RailOutcome("ctx", False, "bad value")
    
    rails = GuardrailSet()
    rails.add(context_rail)
    
    assert rails.evaluate({"value": 1})[0].passed
    assert not rails.evaluate({"value": 2})[0].passed
