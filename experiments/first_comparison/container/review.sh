#!/bin/sh
set -eu
unset CDPATH
here=$(cd "$(dirname "$0")" && pwd -P)
exec python3 -I "$here/host.py" "$@"
