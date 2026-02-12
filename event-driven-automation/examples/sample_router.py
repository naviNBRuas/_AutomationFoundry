from event_driven_automation import Event, Route, EventRouter


def is_user_event(event: Event) -> bool:
    return event.type == "user.created"


def handle_user_created(event: Event) -> str:
    return f"welcome {event.payload.get('email')}"


def is_billing_event(event: Event) -> bool:
    return event.type.startswith("billing.")


def handle_billing(event: Event) -> str:
    return f"billing event {event.type} amount={event.payload.get('amount')}"


def main() -> None:
    router = EventRouter()
    router.add_route(Route(name="user", predicate=is_user_event, handler=handle_user_created))
    router.add_route(Route(name="billing", predicate=is_billing_event, handler=handle_billing))

    events = [
        Event(id="1", type="user.created", source="auth", payload={"email": "a@example.com"}),
        Event(id="2", type="billing.charge", source="billing", payload={"amount": 42}),
    ]

    for ev in events:
        results = router.dispatch(ev)
        print(ev.id, results)


if __name__ == "__main__":
    main()
