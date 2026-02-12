from typing import Dict, Any, List
from simulation_toolkit import Simulator, Step

class CallableStep:
    def __init__(self, val: int) -> None:
        self.val = val
        self.__name__ = "CallableStep"

    def __call__(self, context: Dict[str, Any]) -> int:
        return self.val

def test_protocol_adherence() -> None:
    # Verify a simple function adheres to Step
    def my_step(context: Dict[str, Any]) -> int:
        return 1
    
    assert isinstance(my_step, Step)

    # Verify a callable class adheres to Step
    step_obj = CallableStep(10)
    assert isinstance(step_obj, Step)

def test_simulator_with_mixed_steps() -> None:
    def func_step(context: Dict[str, Any]) -> str:
        return "func"
    
    class ClassStep:
        def __call__(self, context: Dict[str, Any]) -> str:
            return "class"
        
    steps: List[Step] = [func_step, ClassStep()]
    sim = Simulator(steps)
    results = sim.run({})
    
    assert len(results) == 2
    assert results[0].output == "func"
    assert results[1].output == "class"

def test_context_mutation() -> None:
    def modifier(context: Dict[str, Any]) -> bool:
        context["new_key"] = "new_value"
        return True
    
    steps: List[Step] = [modifier]
    initial_ctx: Dict[str, Any] = {"initial": "value"}
    sim = Simulator(steps)
    sim.run(initial_ctx)
    
    # Ensure original context is not modified (since we copy)
    assert "new_key" not in initial_ctx
    assert initial_ctx["initial"] == "value"
