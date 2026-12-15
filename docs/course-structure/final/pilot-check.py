"""Только для ведущего. Проверяем, что учебный дефект воспроизводится в копии."""
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


def run(expected):
    lines = subprocess.check_output([sys.executable,'report.py'], cwd=folder, text=True)
    assert lines.strip() == expected, lines
    print(lines.strip())


with tempfile.TemporaryDirectory() as temp:
    folder = shutil.copytree(Path(__file__).with_name('pilot'),Path(temp)/'report')
    data = folder/'payments.csv'
    orig = data.read_text()
    run('Апрель — 200 ₽. Май — 240 ₽.\nВыручка мастерских выросла на 20%.')
    data.write_text(orig.replace('R5,2026-05-29,Центр,100','R5,2026-05-29,Центр,40'))
    run('Апрель — 200 ₽. Май — 180 ₽.\nВыручка мастерских выросла на -10%.')
