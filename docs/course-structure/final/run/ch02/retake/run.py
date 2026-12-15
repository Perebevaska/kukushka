"""Запуск повторных сдач в отдельных папках. Исходные работы не меняются."""
from pathlib import Path
import tempfile
import shutil
import subprocess
import sys
import nbformat
from nbclient import NotebookClient

here=Path(__file__).resolve().parent
repo=here.parents[5]
failed=False
for mode,project in [('core','autumn'),('full','autumn'),('full','sql')]:
    with tempfile.TemporaryDirectory() as tmp:
        folder=Path(tmp)
        source=here/mode/(project+'.ipynb')
        data=folder/'data'
        data.mkdir()
        names=['orders_3m.csv','shops.csv','menu.csv'] if project=='autumn' else [f'zdb_{x}.csv' for x in ('orders','items','guests','promos','menu','shops')]
        for name in names:
            shutil.copyfile(repo/'site/data'/name,data/name)
        nb=nbformat.read(source,as_version=4)
        for cell in nb.cells:
            if cell.cell_type=='code':
                cell.outputs=[]
                cell.execution_count=None
        NotebookClient(nb,timeout=120,kernel_name='python3',resources={'metadata':{'path':tmp}}).execute()
        path=folder/source.name
        nbformat.write(nb,path)
        print(mode,project,len(nb.cells),flush=True)
        result=subprocess.run([sys.executable,str(repo/'site/notebooks/check_notebook.py'),str(path)],cwd=tmp)
        if result.returncode:
            failed=True
            print('Проверить структуру', mode, project,flush=True)
            continue
        if '--save' in sys.argv:
            for cell in nb.cells:
                for output in cell.get('outputs',[]):
                    if 'text' in output:
                        output.text=output.text.replace(str(data.resolve()),'data').replace(str(data),'data').replace(tmp,'.')
            nbformat.write(nb,source)
sys.exit(int(failed))
