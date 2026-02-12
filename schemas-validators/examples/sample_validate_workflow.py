from schemas_validators import load_json, validate_workflow_definition, ValidationError


def main() -> None:
    # Assuming running from the examples directory or root
    try:
        data = load_json("examples/valid_workflow.json")
    except FileNotFoundError:
        # Try relative to current script if running directly inside examples/
        data = load_json("valid_workflow.json")

    try:
        validate_workflow_definition(data)
        print("workflow definition is valid")
    except ValidationError as exc:
        print("validation failed:", exc)


if __name__ == "__main__":
    main()
