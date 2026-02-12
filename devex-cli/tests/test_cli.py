import pytest
from devex_cli.cli import main

def test_main_list(capsys):
    ret = main(["list"])
    assert ret == 0
    captured = capsys.readouterr()
    assert "workflow-engine" in captured.out

def test_main_validate_missing_arg():
    with pytest.raises(SystemExit):
        main(["validate"])

def test_main_validate_file(tmp_path):
    p = tmp_path / "test.yaml"
    p.write_text("foo: bar")
    ret = main(["validate", str(p)])
    assert ret == 0
