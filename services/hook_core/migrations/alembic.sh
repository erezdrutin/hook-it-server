#!/bin/bash
# Helper script to run alembic commands with correct environment

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/../../.." && pwd)"

export PYTHONPATH="$REPO_ROOT"
cd "$REPO_ROOT"

alembic -c "$SCRIPT_DIR/alembic.ini" "$@"
