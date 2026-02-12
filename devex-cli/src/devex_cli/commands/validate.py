import argparse
import logging
from pathlib import Path
import yaml

logger = logging.getLogger(__name__)


def cmd_validate(args: argparse.Namespace) -> int:
    path = Path(args.file)
    if not path.exists():
        logger.error(f"File not found: {path}")
        return 1

    try:
        with path.open() as f:
            yaml.safe_load(f)
        logger.info(f"Valid YAML: {path}")
        return 0
    except yaml.YAMLError as exc:
        logger.error(f"Invalid YAML: {path}: {exc}")
        return 2
    except Exception:
        logger.exception(f"Unexpected error validating {path}")
        return 3
