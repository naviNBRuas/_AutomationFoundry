from __future__ import annotations

import argparse
import logging
import sys
from typing import Sequence

from devex_cli.commands.list_modules import cmd_list
from devex_cli.commands.validate import cmd_validate


def setup_logging(level: int = logging.INFO) -> None:
    logging.basicConfig(
        level=level,
        format="%(message)s",
        stream=sys.stdout
    )


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="afoundry", description="Automation-Foundry DevEx CLI")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_list = sub.add_parser("list", help="List available modules")
    p_list.set_defaults(func=cmd_list)

    p_validate = sub.add_parser("validate", help="Validate a YAML file")
    p_validate.add_argument("file", help="Path to YAML file")
    p_validate.set_defaults(func=cmd_validate)

    args = parser.parse_args(argv)

    setup_logging()

    return args.func(args)  # type: ignore[no-any-return]


if __name__ == "__main__":
    raise SystemExit(main())