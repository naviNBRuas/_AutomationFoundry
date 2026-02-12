from human_in_the_loop_gates import GateManager, GateRequest


def main() -> None:
    manager = GateManager()
    gate = manager.create(GateRequest(gate_id="deploy-123", subject="prod deploy", required_approvers=2))

    manager.approve(gate.gate_id, actor="alice")
    print("after alice:", manager.get(gate.gate_id))

    manager.approve(gate.gate_id, actor="bob")
    print("after bob:", manager.get(gate.gate_id))

    # Attempting a denial after approval has no effect
    manager.deny(gate.gate_id, actor="eve")
    print("after eve:", manager.get(gate.gate_id))


if __name__ == "__main__":
    main()
