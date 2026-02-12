"""
Schema validation logic for Automation-Foundry workflows.

This module provides functions to validate workflow definitions against
JSON schemas and semantic rules (e.g., unique IDs, valid dependencies).
"""
from __future__ import annotations

import json
import importlib.resources
from pathlib import Path
from typing import Any

import jsonschema
from jsonschema.exceptions import ValidationError as JsonSchemaValidationError

class ValidationError(Exception):
    """Custom validation error wrapper for workflow validation failures."""
    pass

def load_schema(schema_name: str) -> dict[str, Any]:
    """
    Loads a JSON schema from the package's schemas directory.
    
    Args:
        schema_name: The filename of the schema to load.
        
    Returns:
        The loaded schema as a dictionary.
        
    Raises:
        FileNotFoundError: If the schema file cannot be found.
    """
    try:
        # Use importlib.resources to access the schema file within the package
        pkg_files = importlib.resources.files("schemas_validators")
        schema_path = pkg_files.joinpath("schemas").joinpath(schema_name)
        
        if not schema_path.is_file():
             raise FileNotFoundError(f"Schema {schema_name} not found in package resources.")

        content = schema_path.read_text(encoding='utf-8')
        return json.loads(content)
    except (ImportError, TypeError) as e:
        # Fallback mostly for non-standard environments
        base_path = Path(__file__).parent / "schemas"
        schema_file = base_path / schema_name
        if schema_file.exists():
            with schema_file.open(encoding='utf-8') as f:
                return json.load(f)
        raise e

WORKFLOW_SCHEMA_NAME = "workflow-definition.json"

def validate_workflow_definition(data: dict[str, Any]) -> None:
    """
    Validates the given data against the workflow definition schema and performs semantic checks.
    
    Args:
        data: The workflow definition dictionary to validate.
        
    Raises:
        ValidationError: If the data does not conform to the schema or fails semantic checks.
    """
    # 1. Structural Validation (JSON Schema)
    try:
        schema = load_schema(WORKFLOW_SCHEMA_NAME)
        jsonschema.validate(instance=data, schema=schema)
    except JsonSchemaValidationError as e:
        # Create a more readable error message including the path
        path = '/'.join(str(p) for p in e.path) if e.path else 'root'
        raise ValidationError(f"Schema validation failed at '{path}': {e.message}") from e
    except Exception as e:
        raise ValidationError(f"Validation error: {str(e)}") from e

    # 2. Semantic Validation
    _validate_semantics(data)

def _validate_semantics(data: dict[str, Any]) -> None:
    """
    Performs semantic validation that JSON Schema cannot easily express.
    
    Checks:
    - Task IDs are unique.
    - 'depends_on' references existing task IDs.
    - No self-dependencies.
    """
    tasks = data.get("tasks", [])
    task_ids: set[str] = set()
    
    # Check for duplicate IDs
    for task in tasks:
        tid = task.get("id")
        if tid in task_ids:
            raise ValidationError(f"Duplicate task ID found: '{tid}'. Task IDs must be unique.")
        task_ids.add(tid)
    
    # Check dependencies
    for task in tasks:
        tid = task.get("id")
        deps = task.get("depends_on", [])
        
        for dep in deps:
            if dep == tid:
                raise ValidationError(f"Task '{tid}' depends on itself.")
            if dep not in task_ids:
                raise ValidationError(f"Task '{tid}' depends on unknown task ID: '{dep}'.")

def validate_workflow_file(file_path: str | Path) -> None:
    """
    Validates a workflow definition file.
    
    Args:
        file_path: Path to the JSON file.
        
    Raises:
        ValidationError: If validation fails.
        FileNotFoundError: If file does not exist.
        json.JSONDecodeError: If file is not valid JSON.
    """
    data = load_json(file_path)
    validate_workflow_definition(data)

def load_json(path: str | Path) -> dict[str, Any]:
    """
    Helper to load JSON from a file path.
    
    Args:
        path: Path to the JSON file.
        
    Returns:
        Dictionary containing the JSON data.
    """
    with Path(path).open(encoding='utf-8') as f:
        return json.load(f)