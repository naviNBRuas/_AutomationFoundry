from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Any, List, Dict, Protocol, runtime_checkable

logger = logging.getLogger(__name__)


@dataclass
class SimulationResult:
    """
    Captures the result of a single simulation step.
    
    Attributes:
        step: Name of the step.
        outcome: 'success' or 'failed'.
        output: The return value of the step or the exception if failed.
        metadata: Additional information (e.g., execution time, context snapshot).
    """
    step: str
    outcome: str
    output: Any = None
    metadata: Dict[str, Any] = field(default_factory=dict)


@runtime_checkable
class Step(Protocol):
    """Protocol for a simulation step."""
    
    def __call__(self, context: Dict[str, Any]) -> Any:
        ...


class Simulator:
    """
    A harness for running sequential simulations.
    """
    
    def __init__(self, steps: List[Step]):
        """
        Initialize the simulator.

        Args:
            steps: A list of callables to execute in order.
        """
        self.steps = steps

    def run(self, context: Dict[str, Any]) -> List[SimulationResult]:
        """
        Run the simulation with the given initial context.

        Args:
            context: The initial state dictionary.

        Returns:
            A list of SimulationResult objects.
        """
        results: List[SimulationResult] = []
        ctx = context.copy()
        
        logger.info(f"Starting simulation with {len(self.steps)} steps.")
        
        for idx, step in enumerate(self.steps):
            name = getattr(step, "__name__", f"step_{idx}")
            logger.debug(f"Executing step: {name}")
            
            try:
                out = step(ctx)
                ctx[name] = out
                results.append(SimulationResult(step=name, outcome="success", output=out))
                logger.info(f"Step '{name}' succeeded.")
            except Exception as exc:
                logger.error(f"Step '{name}' failed: {exc}", exc_info=True)
                results.append(SimulationResult(step=name, outcome="failed", output=exc))
                break
        
        logger.info("Simulation complete.")
        return results
