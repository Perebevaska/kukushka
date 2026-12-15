#!/bin/sh
# Из корня. Открывать только одну главу по очереди.
set -eu
d=docs/course-structure/luna/run
ch=${1:?chNN}
mkdir -p "$d/$ch"
.venv/bin/python "$d/desk.py" "$ch" full prepare
case $ch in
ch09|ch10|ch11|ch12|ch13|ch14) ;;
*) .venv/bin/python "$d/desk.py" "$ch" core prepare;;
esac
.venv/bin/python tools/build.py --check --export build/tasks.json
node tools/verify.mjs build/tasks.json "$ch/" > "$d/$ch/verify.log" 2>&1 || { tail -10 "$d/$ch/verify.log"; exit 1; }
tail -1 "$d/$ch/verify.log"
