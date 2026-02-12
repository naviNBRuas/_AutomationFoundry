from rollback_aware_automation import Saga, SagaStep


# Sample forward/rollback handlers

def create_order(ctx: dict) -> str:
    return "order-123"


def cancel_order(ctx: dict) -> str:
    return f"cancel-{ctx.get('create_order')}"


def bill_customer(ctx: dict) -> str:
    raise RuntimeError("billing failed")


def refund_customer(ctx: dict) -> str:
    return f"refund-{ctx.get('bill_customer', 'unknown')}"


def main() -> None:
    saga = Saga(
        [
            SagaStep(name="create_order", forward=create_order, rollback=cancel_order),
            SagaStep(name="bill_customer", forward=bill_customer, rollback=refund_customer),
        ]
    )
    results = saga.execute()
    for res in results:
        print(res.name, res.status, res.forward_output or res.rollback_output, res.error)


if __name__ == "__main__":
    main()
