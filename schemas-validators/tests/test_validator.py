import pytest
import json
from pathlib import Path
from schemas_validators import validate_workflow_definition, validate_workflow_file, ValidationError

def test_valid_workflow():
    valid_data = {
        "version": "1.0",
        "tasks": [
            {
                "id": "task-1",
                "run": "echo hello"
            }
        ]
    }
    # Should not raise any exception
    validate_workflow_definition(valid_data)

def test_valid_workflow_with_deps():
    valid_data = {
        "version": "1.0",
        "tasks": [
            {
                "id": "task-1",
                "run": "echo hello",
                "depends_on": ["task-2"]
            },
            {
                "id": "task-2",
                "run": "echo world"
            }
        ]
    }
    validate_workflow_definition(valid_data)

def test_invalid_missing_version():
    invalid_data = {
        "tasks": [
            {
                "id": "task-1",
                "run": "echo hello"
            }
        ]
    }
    with pytest.raises(ValidationError) as excinfo:
        validate_workflow_definition(invalid_data)
    assert "'version' is a required property" in str(excinfo.value)

def test_invalid_missing_tasks():
    invalid_data = {
        "version": "1.0"
    }
    with pytest.raises(ValidationError) as excinfo:
        validate_workflow_definition(invalid_data)
    assert "'tasks' is a required property" in str(excinfo.value)

def test_invalid_task_missing_run():
    invalid_data = {
        "version": "1.0",
        "tasks": [
            {
                "id": "task-1"
                # missing 'run'
            }
        ]
    }
    with pytest.raises(ValidationError) as excinfo:
        validate_workflow_definition(invalid_data)
    assert "'run' is a required property" in str(excinfo.value)

def test_invalid_tasks_type():
    invalid_data = {
        "version": "1.0",
        "tasks": "not a list"
    }
    with pytest.raises(ValidationError) as excinfo:
        validate_workflow_definition(invalid_data)
    assert "is not of type 'array'" in str(excinfo.value)

# Semantic Validation Tests

def test_invalid_duplicate_ids():
    invalid_data = {
        "version": "1.0",
        "tasks": [
            {"id": "task-1", "run": "echo 1"},
            {"id": "task-1", "run": "echo 2"}
        ]
    }
    with pytest.raises(ValidationError) as excinfo:
        validate_workflow_definition(invalid_data)
    assert "Duplicate task ID found: 'task-1'" in str(excinfo.value)

def test_invalid_dependency_missing():
    invalid_data = {
        "version": "1.0",
        "tasks": [
            {
                "id": "task-1",
                "run": "echo 1",
                "depends_on": ["non-existent-task"]
            }
        ]
    }
    with pytest.raises(ValidationError) as excinfo:
        validate_workflow_definition(invalid_data)
    assert "depends on unknown task ID: 'non-existent-task'" in str(excinfo.value)

def test_invalid_self_dependency():
    invalid_data = {
        "version": "1.0",
        "tasks": [
            {
                "id": "task-1",
                "run": "echo 1",
                "depends_on": ["task-1"]
            }
        ]
    }
    with pytest.raises(ValidationError) as excinfo:
        validate_workflow_definition(invalid_data)
    assert "Task 'task-1' depends on itself" in str(excinfo.value)

def test_invalid_id_format():
    invalid_data = {
        "version": "1.0",
        "tasks": [
            {"id": "task with spaces", "run": "echo 1"}
        ]
    }
    with pytest.raises(ValidationError) as excinfo:
        validate_workflow_definition(invalid_data)
    assert "does not match" in str(excinfo.value)

# File Validation Test

def test_validate_workflow_file(tmp_path):
    d = tmp_path / "valid.json"
    content = {
        "version": "1.0",
        "tasks": [{"id": "t1", "run": "ls"}]
    }
    d.write_text(json.dumps(content))
    
    validate_workflow_file(d)

def test_validate_workflow_file_not_found():
    with pytest.raises(FileNotFoundError):
        validate_workflow_file("non-existent.json")