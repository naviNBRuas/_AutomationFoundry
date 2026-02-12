import pytest
from feature_flags.flags import FlagStore, Flag, Toggle, PercentageRollout

def test_validation_empty_name():
    store = FlagStore()
    with pytest.raises(ValueError, match="Name cannot be empty"):
        store.add_flag(Flag(name="", condition=lambda c: True))
    
    with pytest.raises(ValueError, match="Name cannot be empty"):
        store.set_toggle(Toggle(name="", enabled=True))

def test_percentage_rollout():
    """
    Test the built-in PercentageRollout.
    """
    store = FlagStore()
    
    # Create a 50% rollout based on user_id
    rollout = PercentageRollout(percentage=50.0, stickiness_key="user_id")
    flag = Flag(name="rollout-50", condition=rollout)
    store.add_flag(flag)
    
    # We expect deterministic results. 
    # Let's find a user that hashes to < 50 and one > 50.
    # We don't want to rely on specific hash implementation details in the test 
    # if we can avoid it, but for a unit test, we want to ensure it works.
    
    # "user1" -> hash -> ... let's check consistency
    
    res1 = store.evaluate("rollout-50", {"user_id": "user1"})
    res2 = store.evaluate("rollout-50", {"user_id": "user1"})
    assert res1.enabled == res2.enabled
    
    # Test valid range
    with pytest.raises(ValueError):
        PercentageRollout(-1)
    with pytest.raises(ValueError):
        PercentageRollout(101)

def test_percentage_distribution():
    """
    Verify rough distribution for 50% rollout.
    """
    rollout = PercentageRollout(percentage=50.0, stickiness_key="uid")
    
    # Check 1000 items, should be roughly 500
    count = 0
    for i in range(1000):
        if rollout({"uid": str(i)}):
            count += 1
            
    # Allow some variance (e.g. 450-550)
    assert 400 < count < 600
