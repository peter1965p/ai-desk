#!/bin/sh
cd "$(dirname "$0")" || exit 1
p=python3
[ -x venv/bin/python ] && p=venv/bin/python
exec "$p" -m aidesk.app
