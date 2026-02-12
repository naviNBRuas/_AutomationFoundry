from typing import Dict, Any, List, cast
from simulation_toolkit import Simulator, Step

def test_simulator_success() -> None:
    def step1(context: Dict[str, Any]) -> str:
        return "a"
    
    def step2(context: Dict[str, Any]) -> str:
        return cast(str, context["step1"]) + "b"

    steps: List[Step] = [step1, step2]
    sim = Simulator(steps)
    results = sim.run({})
    
    assert len(results) == 2
    assert results[0].outcome == "success"
    assert results[0].output == "a"
    assert results[1].outcome == "success"
    assert results[1].output == "ab"

def test_simulator_failure() -> None:
    def step1(context: Dict[str, Any]) -> str:
        return "a"
    
    def step2(context: Dict[str, Any]) -> str:
        raise ValueError("oops")
        
    def step3(context: Dict[str, Any]) -> str:
        return "c"

    steps: List[Step] = [step1, step2, step3]
    sim = Simulator(steps)
    results = sim.run({})
    
    assert len(results) == 2
    assert results[0].outcome == "success"
    assert results[1].outcome == "failed"
    assert isinstance(results[1].output, ValueError)
