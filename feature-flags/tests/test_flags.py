import pytest
import logging
from feature_flags.flags import FlagStore, Flag, Toggle, FlagEvaluation

def test_flag_store_defaults():
    store = FlagStore()
    eval_result = store.evaluate("non-existent", {})
    assert eval_result.enabled is False
    assert eval_result.reason == "flag not found"

def test_add_and_evaluate_flag():
    store = FlagStore()
    flag = Flag(name="beta-feature", condition=lambda ctx: ctx.get("user_id") == 123)
    store.add_flag(flag)
    
    assert store.evaluate("beta-feature", {"user_id": 123}).enabled is True
    assert store.evaluate("beta-feature", {"user_id": 456}).enabled is False

def test_toggle_override():
    store = FlagStore()
    flag = Flag(name="feature-x", condition=lambda ctx: True)
    store.add_flag(flag)
    
    # Toggle off overrides the true condition
    store.set_toggle(Toggle(name="feature-x", enabled=False))
    
    result = store.evaluate("feature-x", {})
    assert result.enabled is False
    assert result.reason == "toggle override"

def test_condition_error_handling(caplog):
    store = FlagStore()
    
    def buggy_condition(ctx):
        raise ValueError("Something went wrong!")

    flag = Flag(name="buggy-feature", condition=buggy_condition)
    store.add_flag(flag)

    with caplog.at_level(logging.ERROR):
        result = store.evaluate("buggy-feature", {})
    
    assert result.enabled is False
    assert result.reason == "error in condition"
    
    assert "Error evaluating flag 'buggy-feature'" in caplog.text
    assert "Something went wrong!" in caplog.text
