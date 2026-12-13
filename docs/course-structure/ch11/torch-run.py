"""Локальная проверка практикума CPU в чистой папке из корня репозитория."""
import os
from pathlib import Path
import shutil
import tempfile

import nbformat
from nbclient import NotebookClient

source = Path("site/notebooks/extra/ch11-pytorch-tabular.ipynb")
nb = nbformat.read(source, 4)
with tempfile.TemporaryDirectory() as name:
    root = Path(name)
    for key in ("MPLCONFIGDIR","IPYTHONDIR","JUPYTER_CONFIG_DIR","JUPYTER_RUNTIME_DIR","JUPYTER_DATA_DIR"):
        os.environ[key] = str(root / key)
    (root / "data").mkdir()
    shutil.copyfile("site/data/deliveries.csv", root / "data/deliveries.csv")
    for cell in nb.cells:
        if cell.cell_type != 'code':
            continue
        cell.outputs = []
        cell.execution_count = None
        cell.source = cell.source.replace('device = "mps"', 'device = "cpu"').replace('device = "cuda"', 'device = "cpu"')
    NotebookClient(nb, kernel_name="python3", timeout=300).execute(cwd=name)
    for c in nb.cells:
        for out in c.get("outputs", []):
            if out.output_type == "stream" and out.name == "stdout":
                print(out.text.strip())
    for item in ["delivery_net.pt","control-orders.csv","expected-minutes.csv","preparation.json"]:
        assert (root / item).stat().st_size
    print("Ячеек кода", sum(c.cell_type == "code" for c in nb.cells))
