import pytest
import logging
from pathlib import Path
from argparse import Namespace
from devex_cli.commands.validate import cmd_validate

def test_validate_missing_file(tmp_path, caplog):
    caplog.set_level(logging.ERROR)
    p = tmp_path / "missing.yaml"
    args = Namespace(file=str(p))
    ret = cmd_validate(args)
    assert ret == 1
    assert "File not found" in caplog.text

def test_validate_valid_yaml(tmp_path, caplog):
    caplog.set_level(logging.INFO)
    p = tmp_path / "valid.yaml"
    p.write_text("foo: bar\n")
    args = Namespace(file=str(p))
    ret = cmd_validate(args)
    assert ret == 0
    assert "Valid YAML" in caplog.text

def test_validate_invalid_yaml(tmp_path, caplog):
    caplog.set_level(logging.ERROR)
    p = tmp_path / "invalid.yaml"
    p.write_text("foo: [bar")
    args = Namespace(file=str(p))
    ret = cmd_validate(args)
    assert ret == 2
    assert "Invalid YAML" in caplog.text