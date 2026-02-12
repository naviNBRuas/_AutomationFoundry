from typing import Dict, Any
from simulation_toolkit import Simulator


def step_one(context: Dict[str, Any]) -> int:
    return 1


def step_two(context: Dict[str, Any]) -> int:
    return int(context["step_one"]) + 1


def step_three(context: Dict[str, Any]) -> int:
    raise RuntimeError("boom")


def main() -> None:
    # Explicitly list steps to match expected type if using strict checking, 
    # though for runtime execution simply passing the list works.
    steps = [step_one, step_two, step_three]
    sim = Simulator(steps) # type: ignore
    results = sim.run({})
    for r in results:
        print(f"Step: {r.step}, Outcome: {r.outcome}, Output: {r.output}")


if __name__ == "__main__":
    main()
