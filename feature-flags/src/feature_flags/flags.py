from __future__ import annotations

import logging
import threading
import hashlib
from dataclasses import dataclass, field
from typing import Callable, Dict, Any, Optional, Union

logger = logging.getLogger(__name__)


@dataclass
class FlagEvaluation:
    """
    Result of a flag evaluation.

    Attributes:
        name: The name of the flag being evaluated.
        enabled: Whether the flag is enabled.
        reason: A human-readable reason for the result (e.g., 'toggle override', 'condition met').
    """
    name: str
    enabled: bool
    reason: str


# A Condition is a callable that takes a context and returns a boolean.
Condition = Callable[[Dict[str, Any]], bool]


class PercentageRollout:
    """
    A condition that evaluates to True for a percentage of users/requests based on a sticky key.
    
    Attributes:
        percentage: 0.0 to 100.0
        stickiness_key: The key in the context to hash (e.g., 'user_id', 'session_id').
    """
    def __init__(self, percentage: float, stickiness_key: str = "user_id"):
        if not (0 <= percentage <= 100):
            raise ValueError("Percentage must be between 0 and 100")
        self.percentage = percentage
        self.stickiness_key = stickiness_key

    def __call__(self, context: Dict[str, Any]) -> bool:
        key_value = context.get(self.stickiness_key)
        if key_value is None:
            # If the key is missing, default to False (safe fallback) or should we log?
            # For safe rollout, failing closed is usually better.
            return False
        
        # Deterministic hash
        # Use md5 for speed and consistency (security not primary concern here, distribution is)
        hash_input = f"{key_value}".encode("utf-8")
        hash_val = int(hashlib.md5(hash_input).hexdigest(), 16)
        # Modulo 10000 for 0.01% granularity
        normalized = (hash_val % 10000) / 100.0
        
        return normalized < self.percentage


@dataclass
class Flag:
    """
    Represents a dynamic feature flag determined by a condition.

    Attributes:
        name: Unique identifier for the flag.
        condition: A callable that takes a context dictionary and returns True/False.
    """
    name: str
    condition: Condition

    def __post_init__(self):
        if not self.name:
            raise ValueError("Name cannot be empty")


@dataclass
class Toggle:
    """
    Represents a static override (on/off switch) for a feature.

    Attributes:
        name: Unique identifier for the toggle.
        enabled: The forced state of the feature.
    """
    name: str
    enabled: bool

    def __post_init__(self):
        if not self.name:
            raise ValueError("Name cannot be empty")


class FlagStore:
    """
    Thread-safe storage for feature flags and toggles.
    """

    def __init__(self) -> None:
        self._flags: Dict[str, Flag] = {}
        self._toggles: Dict[str, Toggle] = {}
        self._lock = threading.RLock()

    def add_flag(self, flag: Flag) -> None:
        """
        Registers a dynamic flag.

        Args:
            flag: The Flag object to register.
        Raises:
            ValueError: If the flag name is invalid.
        """
        if not flag.name:
            raise ValueError("Name cannot be empty")
            
        with self._lock:
            self._flags[flag.name] = flag
            logger.debug(f"Registered flag: {flag.name}")

    def set_toggle(self, toggle: Toggle) -> None:
        """
        Sets a static toggle override.

        Args:
            toggle: The Toggle object to set.
        Raises:
            ValueError: If the toggle name is invalid.
        """
        if not toggle.name:
            raise ValueError("Name cannot be empty")

        with self._lock:
            self._toggles[toggle.name] = toggle
            logger.debug(f"Set toggle: {toggle.name} -> {toggle.enabled}")

    def evaluate(self, name: str, context: Dict[str, Any]) -> FlagEvaluation:
        """
        Evaluates the status of a feature flag.

        Evaluation Order:
        1. Toggle (Static Override)
        2. Flag (Dynamic Condition)
        3. Default (False)

        Args:
            name: The name of the feature flag.
            context: A dictionary of context data used for evaluation (e.g., user_id, environment).

        Returns:
            FlagEvaluation object containing the result and reason.
        """
        if not name:
             return FlagEvaluation(name=name, enabled=False, reason="invalid name")

        with self._lock:
            # 1. Check Toggle Override
            toggle = self._toggles.get(name)
            if toggle:
                return FlagEvaluation(name=name, enabled=toggle.enabled, reason="toggle override")

            # 2. Check Dynamic Flag
            flag = self._flags.get(name)
            if not flag:
                return FlagEvaluation(name=name, enabled=False, reason="flag not found")

        # Evaluate condition (outside lock for performance/safety)
        try:
            enabled = flag.condition(context)
            return FlagEvaluation(name=name, enabled=enabled, reason="condition evaluation")
        except Exception as e:
            logger.exception(f"Error evaluating flag '{name}': {e}")
            return FlagEvaluation(name=name, enabled=False, reason="error in condition")
