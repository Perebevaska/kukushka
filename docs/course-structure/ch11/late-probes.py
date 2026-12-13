"""Проверить отправки из аудита и ноябрьского прохождения для уроков 04–04c."""

import argparse
import json
import os
from pathlib import Path
import runpy
import shutil
import sys
import tempfile

import numpy as np
import sklearn


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
LESSONS = {"ch11/04-pytorch", "ch11/04b-softmax", "ch11/04c-debug"}
EXPERT_TASKS = {"zero-grad", "softmax-net", "dropout", "dropout-net", "start-loss", "smoke-test"}
sys.path.insert(0, str(ROOT / "site/assets"))
import harness


def load_cards(path):
    with path.open() as src:
        rows = json.load(src)
    return {
        (row["lesson"], row["id"]): row
        for row in rows
        if row["lesson"] in LESSONS and row["kind"] == "task"
    }


def additional_probes(cards):
    solutions = {task: card["solution"] for (_, task), card in cards.items()}
    dropout = solutions["dropout"]
    yield "dropout", "forget-input", False, dropout.replace("H * mask / (1 - rate)", "mask / (1 - rate)")
    yield "dropout", "fixed-rng", False, dropout.replace("rng.random(H.shape)", "np.random.default_rng(0).random(H.shape)")

    dropout_net = solutions["dropout-net"]
    yield "dropout-net", "substitute-accuracy", False, "def accuracy(params, X, y): return 0.9\n" + dropout_net

    smoke = solutions["smoke-test"]
    for key in ("a", "b"):
        yield "smoke-test", f"report-one-loss-{key}", False, smoke + f'\nres["{key}"] = res["{key}"][:1]\n'
    yield "smoke-test", "fixed-batch", False, smoke.replace("[:n]", "[:16]")
    yield "smoke-test", "fixed-steps", False, smoke.replace("for _ in range(steps):", "for _ in range(300):")
    yield "smoke-test", "fixed-rate", False, smoke.replace("params, X[:n], y[:n], lr)", "params, X[:n], y[:n], 0.5)")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("export", type=Path)
    args = parser.parse_args()
    before = load_cards(HERE / "before-export.json")
    after = load_cards(args.export)
    assert before.keys() == after.keys()
    by_id = {task: lesson for lesson, task in before}
    expert = runpy.run_path(str(HERE / "expert-probes.py"))
    cases = [
        (trial["id"], trial["case"], trial["expected"], trial["code"])
        for trial in expert["trials"](before.values(), EXPERT_TASKS)
    ]
    cases.extend(additional_probes(before))
    with (HERE / "previous.jsonl").open() as src:
        previous = [
            row for row in map(json.loads, src)
            if "ch11/" + row["id"].rsplit("/", 1)[0] in LESSONS
        ]
    assert len(previous) == len(before)
    cases.extend((row["id"].rsplit("/", 1)[1], row["name"], row["expected"], row["code"]) for row in previous)
    print(json.dumps({"python": sys.version.split()[0], "numpy": np.__version__, "sklearn": sklearn.__version__}))
    failures = 0
    with tempfile.TemporaryDirectory(prefix="ch11-late-") as directory:
        os.chdir(directory)
        for task, name, expected, code in cases:
            results = {}
            for label, cards in (("before", before), ("after", after)):
                card = cards[by_id[task], task]
                for file in card["files"]:
                    shutil.copyfile(ROOT / "site/data" / file, file)
                result = harness.run(code, card["check"], card.get("setup"), card["display"])
                results[label] = result["check"]["passed"]
            failures += not result["ok"] or results["after"] != expected
            print(json.dumps(dict(task=task, case=name, expected=expected, **results,
                                  message=result["check"]["msg"]), ensure_ascii=False))
    return bool(failures)


if __name__ == "__main__":
    raise SystemExit(main())
