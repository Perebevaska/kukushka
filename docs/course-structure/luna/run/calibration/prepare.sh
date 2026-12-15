#!/bin/sh
# Создаёт отдельную учебную копию для сверки версии, не переключая Git.
set -eu
mkdir -p build
work=$(mktemp -d)
git archive 04db136e content tools site/data site/assets/harness.py | tar -xf - -C "$work"
.venv/bin/python "$work/tools/build.py" --check --export "$work/all.json"
.venv/bin/python - "$work/all.json" <<'PY'
import json,sys
from pathlib import Path
cards=[c for c in json.loads(Path(sys.argv[1]).read_text()) if c['lesson'].startswith('ch01/') and c.get('solution')]
assert len(cards)==161
Path('build/luna-old-cards.json').write_text(json.dumps(cards,ensure_ascii=False))
PY
