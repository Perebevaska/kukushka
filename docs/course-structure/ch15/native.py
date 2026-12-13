"""Replay public chapter examples in an isolated local directory."""
import argparse
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import time
from importlib.metadata import version

HERE = Path(__file__).resolve().parent
DATA = HERE.parents[2] / "site/data"
SOURCE = HERE.parents[2] / "content/ch15"

def examples(lesson):
    text = (SOURCE / (lesson + ".md")).read_text().split("## task:")[0]
    return re.findall(r"^```python(?: static)?\n(.*?)^```", text, re.S | re.M)

def service():
    import requests
    ns = {}
    artifact = examples("01-artifact")
    for index in (0, 1, 5):
        exec(artifact[index], ns)
    shutil.copy("card.json", "models/churn/1.0/card.json")
    service_example = examples("02b-service-run")[2]
    Path("service.py").write_text(service_example)
    url = "http://127.0.0.1:18479"
    proc = subprocess.Popen([sys.executable, "-m", "uvicorn", "service:app", "--host", "127.0.0.1", "--port", "18479"])
    try:
        for _ in range(150):
            if proc.poll() is not None:
                raise RuntimeError(f"uvicorn exit {proc.returncode}")
            try:
                if requests.get(url + "/docs", timeout=1).status_code == 200:
                    break
            except requests.ConnectionError:
                time.sleep(.1)
        else:
            raise TimeoutError("Startup timed out")
        payload = dict(city="Пермь", fav_category="кофе", tenure_months=12, app=0, visits_90d=4,
                       days_since_last=8, avg_check=446, delivery_share=.04, promo_used=1, complaints=0)
        for change, expected in [({},200), ({"visits_90d":0},200), ({"avg_check":None},200),
                                 ({"visits_90d":-1},422), ({"visits_90d":True},422),
                                 ({"visits_90d":-1,"delivery_share":2},422)]:
            r = requests.post(url + "/predict",json=payload|change,timeout=10)
            print("http", change, r.status_code, r.json(), flush=True)
            assert r.status_code == expected
            if len(change)==2:
                assert len(r.json()["detail"])==2
    finally:
        proc.terminate()
        proc.wait(timeout=20)

def mlflow_run():
    blocks = examples("03-experiments")
    ns = {}
    for i in (0, 6, 7):
        exec(blocks[i], ns)
    assert (ns["runs"].status == "FINISHED").sum() == 3
    assert len(ns["rows"]) == 20
    assert abs(ns["loaded"].predict_proba(ns["rows"]) - ns["expected"]).max() < 1e-9
    subprocess.run([sys.executable, "-c", """
import mlflow
import mlflow.sklearn
import numpy as np
import pandas as pd
import sys
control = mlflow.artifacts.load_dict(f"runs:/{sys.argv[1]}/control/predictions.json")
rows = pd.DataFrame(control["data"], columns=control["columns"], index=control["guest_id"])
assert rows.index.is_unique
model = mlflow.sklearn.load_model("models:/churn@champion")
actual = pd.DataFrame(model.predict_proba(rows.iloc[::-1]), index=rows.index[::-1]).loc[rows.index]
expected = np.asarray(control["expected"])
np.testing.assert_allclose(actual, expected, rtol=0, atol=1e-9)
expected[5, 1] += .01
mismatch = rows.index[(abs(actual.to_numpy()-expected)>1e-9).any(axis=1)]
assert mismatch.tolist() == [rows.index[5]]
print("registry fresh process, reversed, one mismatch", mismatch.tolist())
""", ns['best_run']], check=True)
    print(ns["runs"][["status","tags.mlflow.runName","metrics.cv_auc_mean"]].to_string(index=False))
    print("registry golden rows",len(ns["rows"]),"max abs delta",float(abs(ns["loaded"].predict_proba(ns["rows"]) - ns["expected"]).max()))

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("case", choices=["mlflow", "service"])
    mode = parser.parse_args().case
    print({pkg:version(pkg) for pkg in ["fastapi","pydantic","uvicorn","mlflow","skops","scikit-learn","joblib","numpy","pandas"]}, flush=True)
    with tempfile.TemporaryDirectory(prefix="ch15-native-") as folder:
        os.chdir(folder)
        shutil.copy(DATA / "guests_churn.csv", ".")
        if mode == "service":
            service()
        else:
            os.environ["MLFLOW_TRACKING_URI"] = "sqlite:///" + str(Path.cwd() / "mlflow.db")
            os.environ["MLFLOW_ENABLE_ARTIFACTS_PROGRESS_BAR"] = "false"
            mlflow_run()
