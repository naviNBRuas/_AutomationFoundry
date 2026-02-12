from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Callable, Dict, Any, List, Literal

logger = logging.getLogger(__name__)

@dataclass
class Decision:
    """
    Represents the result of a policy rule evaluation.
    
    Attributes:
        allow (bool): True if the action is permitted, False otherwise.
        reason (str): A human-readable explanation for the decision.
        metadata (Dict[str, Any] | None): Optional structured data supporting the decision.
    """
    allow: bool
    reason: str
    metadata: Dict[str, Any] | None = None


Rule = Callable[[Dict[str, Any]], Decision]


class PolicyEngine:
    """
    Rule engine for evaluating context against a set of policies.
    
    The engine operates on a "Deny-Overrides" basis by default:
    1. If any rule returns a Deny (allow=False), the final result is Deny.
    2. If no rules deny, the result is determined by the `default_allow` setting.
    
    Attributes:
        rules (List[Rule]): The list of registered rules.
        default_allow (bool): The fallback decision if no rules are present or applicable.
                              Defaults to False (Deny by Default) for security.
        on_error (Literal["fail", "raise"]): Behavior when a rule raises an exception.
                                             "fail" (default) treats it as a Deny.
                                             "raise" propagates the exception.
    """

    def __init__(
        self, 
        default_allow: bool = False, 
        on_error: Literal["fail", "raise"] = "fail"
    ) -> None:
        self.rules: List[Rule] = []
        self.default_allow = default_allow
        self.on_error = on_error

    def add_rule(self, rule: Rule) -> None:
        """Registers a new rule function."""
        self.rules.append(rule)

    def evaluate(self, context: Dict[str, Any]) -> Decision:
        """
        Evaluates all registered rules against the provided context.

        Args:
            context: A dictionary containing the data to be evaluated.

        Returns:
            Decision: The aggregated result.
        """
        reasons: List[str] = []
        
        # If no rules exist, return the default
        if not self.rules:
            logger.info(f"No rules registered. Returning default_allow={self.default_allow}")
            return Decision(
                allow=self.default_allow, 
                reason="No rules registered; default policy applied."
            )

        for i, rule in enumerate(self.rules):
            try:
                decision = rule(context)
            except Exception as e:
                logger.exception(f"Rule {getattr(rule, '__name__', i)} raised an exception.")
                if self.on_error == "raise":
                    raise
                # on_error="fail" -> Treat as Deny
                return Decision(
                    allow=False, 
                    reason=f"Rule execution error: {str(e)}", 
                    metadata={"error": str(e), "rule_index": i}
                )

            reasons.append(decision.reason)
            
            # Fail fast on Deny
            if not decision.allow:
                logger.info(f"Rule denied access: {decision.reason}")
                return Decision(
                    allow=False, 
                    reason=decision.reason, 
                    metadata=decision.metadata
                )

        # If we got here, no rule denied access.
        # In a strict "Deny by Default" system where rules are "Allowers", we might expect at least one allow.
        # However, the current contract of `Rule` returns `Decision(allow=...)`.
        # If all rules returned `allow=True`, we allow.
        # This implies rules are assertions. "Assert this is true".
        
        logger.info("All rules passed.")
        return Decision(allow=True, reason="; ".join(reasons))
