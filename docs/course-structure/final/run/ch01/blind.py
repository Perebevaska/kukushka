"""Подготовить открытый вопрос и перемешанные варианты для критика теста."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from lesson import materials

s,_,_=materials('ch01','test','critic')
first,choices=s.split('\nc1 ',1)
Path('/tmp/ds01-open.md').write_text(first)
Path('/tmp/ds01-quiz.md').write_text('c1 '+choices)
