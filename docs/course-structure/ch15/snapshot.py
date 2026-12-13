"""Воспроизвести ограниченную выдачу до открытия контрольного квартала."""
import sqlite3
import sys
from pathlib import Path

def snapshot(src, output):
    if output.exists():
        raise FileExistsError(output)
    with sqlite3.connect(src.as_uri() + '?mode=ro', uri=True) as db, sqlite3.connect(output) as out:
        for name, date in [('clients', 'created_at'), ('contracts', 'start_date'), ('orders', 'order_date'),
                           ('tickets', 'created_at'), ('invoices', 'due_date')]:
            schema = db.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name=?", (name,)).fetchone()[0]
            out.execute(schema)
            keys = [r[1] for r in db.execute(f'PRAGMA table_info({name})')]
            cols = [f"CASE WHEN {k} <= '2026-06-30' THEN {k} END" if k in ('end_date', 'paid_date') else
                    "NULL" if k == 'resolved_hours' else k for k in keys]
            rows = db.execute(f"SELECT {','.join(cols)} FROM {name} WHERE {date} <= '2026-06-30'")
            out.executemany(f"INSERT INTO {name} VALUES ({','.join('?'*len(keys))})", rows)
            print(name, out.execute(f'SELECT COUNT(*) FROM {name}').fetchone()[0])

if __name__ == '__main__':
    snapshot(Path('site/data/office.db').resolve(), Path(sys.argv[1]))
