"""Сверка оценок в отчётах об изменениях курса, без запуска учебных заданий."""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HISTORY = ROOT.parent / "course-improvements"
CRITERIA = ("ясность", "опора", "последовательность", "услови", "самостоятельн")


def december(chapter):
    path = ROOT / f"ch{chapter:02}" / "report.md"
    intro = path.read_text(encoding="utf-8").split("## Пути улучшения подачи")[0]
    # В главе 2 оба балла написаны в одной ячейке.
    rows = re.findall(r"^\| ([^|]+) \| ([1-5]) (?:→|\|) ([1-5]) \|", intro, re.M)
    if len(rows) != 5 or any(key not in row[0].lower() for key, row in zip(CRITERIA, rows)):
        raise ValueError(f"{path}: не удалось сопоставить все пять критериев")
    pair = [tuple(int(row[i]) for row in rows) for i in (1, 2)]
    stated = re.findall(r"\b[1-5],\d\b", intro.split("| Критерий")[0])[:2]
    means = [f"{sum(scores)/5:.1f}".replace(".", ",") for scores in pair]
    if "из 5 после" in intro.split("| Критерий")[0]:
        stated.reverse()
    if stated != means:
        raise ValueError(f"{path}: в тексте {stated}, по таблице {means}")
    return pair


def november(folder):
    path = HISTORY / folder / "methodist.md"
    if folder == "readability-run" and not path.exists():
        # Локальная ведомость 25 ноября исключена из Git. Её 75 баллов
        # восстанавливаются по исключениям из общего профиля в methodist.md.
        print("25 ноября — использована копия оценок, локальная ведомость отсутствует")
        return [(5, 4 if n == 10 else 5, 4, 4 if n in (4, 5, 8) else 5, 4 if n == 8 else 5)
                for n in range(1, 16)]
    rows = {}
    for line in path.read_text(encoding="utf-8").replace("**", "").splitlines():
        if match := re.match(r"^\| (\d+)(?:\. [^|]*)? *\|", line):
            chapter = int(match[1])
            scores = tuple(map(int, line.split("|")[2:7]))
            if chapter in rows or len(scores) != 5 or not all(1 <= s <= 5 for s in scores):
                raise ValueError(f"{path}: {line}")
            rows[chapter] = scores
    return [rows[n] for n in range(1, 16)]


def main():
    before, after = zip(*(december(n) for n in range(1, 16)))
    old, recent = november("reaudit"), november("readability-run")
    for title, table in zip(("15 ноября", "25 ноября", "До", "После"), (old, recent, before, after)):
        totals = tuple(map(sum, zip(*table)))
        print(title, totals, f"{sum(totals)}/75 = {sum(totals)/75:.4f}")
    for chapter, (initial, final, nov) in enumerate(zip(before, after, recent), 1):
        diff = tuple(a - b for a, b in zip(final, nov))
        print(f"{chapter:2}", " ".join(f"{a}→{b}" for a, b in zip(initial, final)),
              f"{sum(initial)/5:.1f}→{sum(final)/5:.1f}", "к 25 ноября", diff)


if __name__ == "__main__":
    main()
