from devex_cli.commands.list_modules import cmd_list, MODULES

def test_list_modules(capsys):
    cmd_list(None)
    captured = capsys.readouterr()
    for m in MODULES:
        assert m in captured.out
