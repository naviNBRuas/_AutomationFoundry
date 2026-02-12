from workflow_engine import Task, make_workflow, WorkflowEngine


def task_fetch(_: dict) -> dict:
    return {"records": [1, 2, 3]}


def task_sum(ctx: dict) -> int:
    return sum(ctx["fetch"]["records"])


def task_format(ctx: dict) -> str:
    return f"Total is {ctx['sum']}"


def main() -> None:
    workflow = make_workflow(
        [
            Task("fetch", task_fetch),
            Task("sum", task_sum, depends_on=["fetch"]),
            Task("format", task_format, depends_on=["sum"]),
        ]
    )

    engine = WorkflowEngine(workflow)
    results = engine.run()
    for result in results:
        print(result.task_id, result.status, result.output)


if __name__ == "__main__":
    main()
