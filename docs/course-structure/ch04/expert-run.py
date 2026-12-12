"""Run generated probes through the course harness in CPython or Pyodide."""
import json
import sys
from pathlib import Path

import pandas as pd

import _dsc_harness as harness


def run_cases(tasks, cases, data_dir, work_dir):
    records = []
    data_dir, work_dir = Path(data_dir).resolve(), Path(work_dir).resolve()
    for case in cases:
        item = tasks[case["task"]]
        for name in item["files"]:
            target = work_dir / name
            if name in case["fixture"]:
                target.write_text(case["fixture"][name], encoding="utf-8")
            else:
                target.write_bytes((data_dir / name).read_bytes())
        result = harness.run(case["code"], item["check"], item["setup"] or None, item["display"])
        error = result.get("error") or {}
        check = result.get("check") or {}
        record = {key: case[key] for key in ("task", "name", "expected")}
        record.update(actual=bool(check.get("passed")), message=error.get("text") or check.get("msg"),
                      error=error.get("type"))
        if case["name"] == "change-courier-mix":
            record["out"] = result.get("out")
        records.append(json.dumps(record, ensure_ascii=False))
    return "\n".join(records)


def read_inputs(task_file, case_file):
    tasks = {
        item["lesson"][5:] + "/" + item["id"]: item
        for item in json.loads(Path(task_file).read_text(encoding="utf-8"))
        if item["lesson"].startswith("ch04/") and item.get("solution")
    }
    return tasks, json.loads(Path(case_file).read_text(encoding="utf-8"))


if __name__ == "__main__":
    import os
    import tempfile

    tasks, cases = read_inputs(*sys.argv[1:3])
    root = Path(sys.argv[3]).resolve()
    with tempfile.TemporaryDirectory(prefix="expert-", dir=sys.argv[4]) as tmp:
        os.chdir(tmp)
        print(run_cases(tasks, cases, root / "site/data", tmp))
    print("CPython", sys.version.split()[0], "pandas", pd.__version__, "проб", len(cases), file=sys.stderr)
