import re
import sqlite3 as db
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent
DB = ROOT / 'shop.db'
COUNTS = dict(customers=20, products=12, orders=200, order_items=395)


def setup(target=DB):
    with TemporaryDirectory(dir=target.parent) as tmp:
        temp = Path(tmp) / 'shop.db'
        with closing(db.connect(temp)) as con:
            con.executescript((ROOT / 'shop.sql').read_text())
            schema = [r[0] for r in con.execute(
                "SELECT sql FROM sqlite_schema WHERE type='table' ORDER BY rowid")]
            counts = {t: con.execute(f'SELECT count(*) FROM {t}').fetchone()[0]
                      for t in COUNTS}
            if (counts != COUNTS or len(schema) != 4 or
                    con.execute('PRAGMA foreign_key_check').fetchone() or
                    con.execute('PRAGMA integrity_check').fetchone()[0] != 'ok'):
                raise ValueError('Unexpected shop data')
        temp.replace(target)
        return schema, counts


def query(sql, params=(), path=DB):
    if not re.match(r'(?i)^\s*(select|with)\b', sql) or len(sql) > 4000:
        raise ValueError('Expected one SELECT')
    reads = set()

    def authorize(action, table, column, database, source):
        if action == db.SQLITE_SELECT:
            return db.SQLITE_OK
        if action == db.SQLITE_READ and table in COUNTS and database in ('main', None):
            reads.add(table)
            return db.SQLITE_OK
        if action == db.SQLITE_FUNCTION and column in {
                'sum', 'count', 'avg', 'max', 'min', 'round', 'lower', 'upper',
                'date', 'strftime', 'like', 'coalesce', 'substr'}:
            return db.SQLITE_OK
        return db.SQLITE_DENY

    with closing(db.connect(path.as_uri() + '?mode=ro', uri=True, timeout=2)) as con:
        con.execute('PRAGMA query_only=ON')
        con.setconfig(db.SQLITE_DBCONFIG_DQS_DML, False)
        con.setlimit(db.SQLITE_LIMIT_LENGTH, 16384)
        con.setlimit(db.SQLITE_LIMIT_COLUMN, 32)
        con.set_authorizer(authorize)
        con.set_progress_handler(lambda: 1, 500000)
        cursor = con.execute(sql, params)
        if not reads or not cursor.description:
            raise ValueError('No shop table')
        rows = cursor.fetchmany(101)
        return [d[0] for d in cursor.description], rows[:100], len(rows) > 100


if __name__ == '__main__':
    for part in setup():
        print(part)
