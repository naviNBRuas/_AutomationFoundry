import unittest
from policy_as_code import PolicyEngine, Decision

class TestPolicyEngine(unittest.TestCase):
    def test_empty_rules_deny_by_default(self):
        """New implementation denies if no rules are present (default secure)."""
        engine = PolicyEngine()  # default_allow=False
        decision = engine.evaluate({})
        self.assertFalse(decision.allow)
        self.assertIn("default policy applied", decision.reason)

    def test_empty_rules_allow_explicit(self):
        """Test explicit default allow behavior."""
        engine = PolicyEngine(default_allow=True)
        decision = engine.evaluate({})
        self.assertTrue(decision.allow)

    def test_single_deny_rule(self):
        engine = PolicyEngine()
        engine.add_rule(lambda ctx: Decision(allow=False, reason="denied"))
        decision = engine.evaluate({})
        self.assertFalse(decision.allow)
        self.assertEqual(decision.reason, "denied")

    def test_single_allow_rule(self):
        engine = PolicyEngine()
        engine.add_rule(lambda ctx: Decision(allow=True, reason="allowed"))
        decision = engine.evaluate({})
        self.assertTrue(decision.allow)

    def test_multiple_rules_short_circuit(self):
        """Ensure that if the first rule denies, the second is not executed (or result is deny)."""
        engine = PolicyEngine()
        engine.add_rule(lambda ctx: Decision(allow=False, reason="first"))
        engine.add_rule(lambda ctx: Decision(allow=True, reason="second"))
        
        decision = engine.evaluate({})
        self.assertFalse(decision.allow)
        self.assertEqual(decision.reason, "first")

    def test_exception_in_rule_fail_safe(self):
        """Test that exceptions are caught and treated as deny by default."""
        engine = PolicyEngine()
        def crashing_rule(ctx):
            raise ValueError("Crash")
        
        engine.add_rule(crashing_rule)
        
        # Should not raise, but return Deny
        decision = engine.evaluate({})
        self.assertFalse(decision.allow)
        self.assertIn("Rule execution error", decision.reason)

    def test_exception_in_rule_raise(self):
        """Test that exceptions can be raised if configured."""
        engine = PolicyEngine(on_error="raise")
        def crashing_rule(ctx):
            raise ValueError("Crash")
        
        engine.add_rule(crashing_rule)
        
        with self.assertRaises(ValueError):
            engine.evaluate({})

if __name__ == '__main__':
    unittest.main()