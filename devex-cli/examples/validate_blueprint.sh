#!/usr/bin/env bash
set -euo pipefail
HERE=$(dirname "$0")
ROOT=$(cd "$HERE/.." && pwd)
python -m devex_cli.cli validate "$ROOT/../playbooks-blueprints/blueprints/deploy-canary.yaml"
