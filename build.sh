#!/bin/sh
set -eu
project_directory=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
exec python3 "$project_directory/tools/build.py" "$@"
