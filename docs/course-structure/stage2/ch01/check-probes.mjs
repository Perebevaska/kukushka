import { readFileSync } from 'node:fs';
import { dirname, join, relative, resolve } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const folder = dirname(fileURLToPath(import.meta.url));
const root = resolve(folder, '../../../..');
const pyodideDirectory = join(root, 'site/assets/vendor/pyodide');
const { loadPyodide } = await import(pathToFileURL(join(pyodideDirectory, 'pyodide.mjs')).href);
const py = await loadPyodide({ indexURL: pyodideDirectory + '/' });

const exportPath = resolve(process.argv[2] ?? join(root, 'build/tasks.json'));
const exportData = readFileSync(exportPath);
const chapterFiles = new Set(JSON.parse(exportData)
  .filter(card => card.lesson.startsWith('ch01/'))
  .flatMap(card => card.files));
const virtualRoot = '/home/pyodide/course-audit';
const script = relative(root, join(folder, 'check-probes.py'));
const paths = [script, 'site/assets/harness.py', ...Array.from(chapterFiles, file => 'site/data/' + file)];
for (const path of paths) {
  const virtualPath = join(virtualRoot, path);
  py.FS.mkdirTree(dirname(virtualPath));
  py.FS.writeFile(virtualPath, readFileSync(join(root, path)));
}
py.FS.mkdirTree(join(virtualRoot, 'build'));
py.FS.writeFile(join(virtualRoot, 'build/tasks.json'), exportData);
py.runPython(`
import runpy
import sys
sys.argv = [${JSON.stringify(join(virtualRoot, script))}]
runpy.run_path(sys.argv[0], run_name="__main__")
`);
