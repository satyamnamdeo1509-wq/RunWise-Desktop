"""SQLite data layer. Fully compatible with RunWise V3 database tables."""
from __future__ import annotations
import csv, io, os, shutil, sqlite3
from contextlib import contextmanager
from datetime import date, datetime
from pathlib import Path
from .core import validate_run, training_load


def data_dir():
    if os.environ.get('RUNWISE_DATA_DIR'):
        return Path(os.environ['RUNWISE_DATA_DIR']).expanduser()
    if os.sys.platform == 'darwin':
        return Path.home() / 'Library' / 'Application Support' / 'RunWiseDesktop'
    return Path.home() / '.runwise_desktop'


def database_path(demo=False):
    return data_dir() / ('runwise_demo.db' if demo else 'runwise.db')


@contextmanager
def connect(path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path),timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute('PRAGMA busy_timeout=10000')
    try:
        with conn:
            yield conn
    finally:
        conn.close()


def initialize(path):
    with connect(path) as c:
        c.executescript('''
            CREATE TABLE IF NOT EXISTS runs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT NOT NULL,
                distance_km REAL NOT NULL CHECK(distance_km>0),
                duration_min REAL NOT NULL CHECK(duration_min>0),
                rpe INTEGER NOT NULL CHECK(rpe BETWEEN 1 AND 10),
                notes TEXT DEFAULT '',
                session_load REAL NOT NULL
            );
            CREATE TABLE IF NOT EXISTS wellness (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT NOT NULL,
                sleep_hours REAL NOT NULL,
                soreness INTEGER NOT NULL CHECK(soreness BETWEEN 1 AND 10),
                energy INTEGER NOT NULL CHECK(energy BETWEEN 1 AND 10)
            );
            CREATE TABLE IF NOT EXISTS goals (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                target_minutes REAL NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
            CREATE TABLE IF NOT EXISTS runner_profile (
                id INTEGER PRIMARY KEY CHECK(id=1),
                name TEXT NOT NULL DEFAULT 'Runner',
                experience TEXT NOT NULL DEFAULT 'Beginner',
                weekly_target_km REAL NOT NULL DEFAULT 20,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
            CREATE INDEX IF NOT EXISTS ix_runs_date ON runs(date);
            CREATE INDEX IF NOT EXISTS ix_wellness_date ON wellness(date);
        ''')


def fetch(path,table):
    if table not in ('runs','wellness','goals','runner_profile'):
        raise ValueError('Unknown table')
    with connect(path) as c:
        rows=c.execute(f'SELECT * FROM {table} ORDER BY id').fetchall()
    return [dict(r) for r in rows]


def insert_run(path,day,distance,duration,rpe,notes=''):
    day,distance,duration,rpe=validate_run(day,distance,duration,rpe)
    with connect(path) as c:
        c.execute('INSERT INTO runs (date,distance_km,duration_min,rpe,notes,session_load) VALUES (?,?,?,?,?,?)',
                  (day,distance,duration,rpe,str(notes)[:500],training_load(duration,rpe)))


def update_run(path,run_id,day,distance,duration,rpe,notes=''):
    day,distance,duration,rpe=validate_run(day,distance,duration,rpe)
    with connect(path) as c:
        res=c.execute('UPDATE runs SET date=?, distance_km=?,duration_min=?,rpe=?,notes=?,session_load=? WHERE id=?',
                      (day,distance,duration,rpe,str(notes)[:500],training_load(duration,rpe),int(run_id)))
    return res.rowcount == 1


def delete_run(path,run_id):
    with connect(path) as c:
        return c.execute('DELETE FROM runs WHERE id=?',(int(run_id),)).rowcount == 1


def add_wellness(path,day,sleep,soreness,energy):
    day=date.fromisoformat(day).isoformat()
    if date.fromisoformat(day)>date.today(): raise ValueError('Wellness date cannot be in the future.')
    sleep,soreness,energy=float(sleep),int(soreness),int(energy)
    if not (0<=sleep<=24 and 1<=soreness<=10 and 1<=energy<=10):
        raise ValueError('Sleep must be 0–24 hours; energy/soreness 1–10.')
    with connect(path) as c:
        row=c.execute('SELECT id FROM wellness WHERE date=? ORDER BY id DESC LIMIT 1',(day,)).fetchone()
        if row:
            c.execute('UPDATE wellness SET sleep_hours=?,soreness=?,energy=? WHERE id=?',
                      (sleep,soreness,energy,row['id']))
        else:
            c.execute('INSERT INTO wellness(date,sleep_hours,soreness,energy) VALUES (?,?,?,?)',
                      (day,sleep,soreness,energy))


def get_profile(path):
    rows=fetch(path,'runner_profile')
    return rows[-1] if rows else {'name':'Runner','experience':'Beginner','weekly_target_km':20.}


def set_profile(path,name,experience,weekly_km):
    name=str(name).strip()[:120] or 'Runner'
    if experience not in ('Beginner','Intermediate','Advanced'):
        raise ValueError('Choose a valid experience level.')
    km=float(weekly_km)
    if not 0<km<=300: raise ValueError('Weekly goal must be 0–300 km (positive).')
    with connect(path) as c:
        c.execute('''INSERT INTO runner_profile(id,name,experience,weekly_target_km)
        VALUES(1,?,?,?) ON CONFLICT(id) DO UPDATE SET
        name=excluded.name,experience=excluded.experience,
        weekly_target_km=excluded.weekly_target_km,updated_at=CURRENT_TIMESTAMP''',
        (name,experience,km))


def get_goal(path):
    rows=fetch(path,'goals')
    return rows[-1] if rows else None


def set_goal(path,minutes):
    minutes=float(minutes)
    if not 5<=minutes<=180: raise ValueError('5K target must be 5–180 minutes.')
    with connect(path) as c:
        c.execute('INSERT INTO goals(name,target_minutes) VALUES(?,?)',
                 (f'5 km under {minutes:g} minutes',minutes))


def backup(path):
    path=Path(path)
    initialize(path)
    dst_dir=data_dir()/'backups'
    dst_dir.mkdir(parents=True,exist_ok=True)
    dst=dst_dir/f'{path.stem}_{datetime.now():%Y%m%d_%H%M%S_%f}.db'
    with sqlite3.connect(path) as src,sqlite3.connect(dst) as out:
        src.backup(out)
    return dst


def seed_demo(path,reference=None):
    """Resets only the DEMO database. Never writes to the personal database."""
    path=Path(path)
    if path.resolve()!=database_path(True).resolve():
        raise ValueError('Demo seed can only reset the separate demo database.')
    initialize(path)
    reference=reference or date.today()
    monday=reference - __import__('datetime').timedelta(days=reference.weekday())
    first=monday-__import__('datetime').timedelta(days=14)
    second=monday-__import__('datetime').timedelta(days=7)
    prior=[(0,4,28,6),(2,5,34,6),(4,4,27.5,7),(6,5,33,7)]
    latest=[(0,5,32,7),(2,6,38,8),(4,7,45,8),(6,8,51,9)]
    with connect(path) as c:
        for table in ('runs','wellness','goals','runner_profile'):
            c.execute(f'DELETE FROM {table}')
    from datetime import timedelta
    for start,rows in ((first,prior),(second,latest)):
        for offset,dist,dur,rpe in rows:
            insert_run(path,str(start+timedelta(days=offset)),dist,dur,rpe,'Demo run')
    add_wellness(path,str(reference),6.5,7,5)
    set_profile(path,'Demo Runner','Beginner',25)
    set_goal(path,30)


def import_v3(path,source):
    """Only into empty destination; source left unchanged. Validates schema before copy."""
    path,source=Path(path),Path(source)
    if not source.is_file(): raise ValueError('V3 database file not found.')
    if source.resolve()==path.resolve(): raise ValueError('Source and destination are identical.')
    initialize(path)
    if any(fetch(path,t) for t in ('runs','wellness','goals','runner_profile')):
        raise ValueError('Destination already has records. Export or back up your data; import is only allowed into an empty workspace.')
    with sqlite3.connect(source) as c:
        tables={r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        if not {'runs','wellness','goals','runner_profile'}.issubset(tables):
            raise ValueError('Selected file is not a compatible RunWise V3 database.')
        needed={'id','date','distance_km','duration_min','rpe','notes','session_load'}
        columns={row[1] for row in c.execute('PRAGMA table_info(runs)')}
        if not needed.issubset(columns): raise ValueError('V3 run table schema is incompatible.')
    old=backup(path)
    with sqlite3.connect(source) as src,sqlite3.connect(path) as dest:
        src.backup(dest)
    initialize(path)
    return old


def validate_csv(raw):
    if not raw or len(raw)>2_000_000: raise ValueError('CSV must be nonempty and smaller than 2 MB.')
    try:
        text=raw.decode('utf-8-sig')
        reader=csv.DictReader(io.StringIO(text))
        if not reader.fieldnames: raise ValueError('CSV is empty.')
        fields=[x.strip().lower() for x in reader.fieldnames]
        if len(fields)!=len(set(fields)):
            raise ValueError('Duplicate CSV header names.')
        if not {'date','distance_km','duration_min','rpe'}.issubset(fields):
            raise ValueError('CSV requires date,distance_km,duration_min,rpe (notes optional).')
        result=[]
        for i, row in enumerate(reader,start=2):
            if i>5001: raise ValueError('Import limit is 5,000 rows.')
            if None in row: raise ValueError(f'Unexpected extra columns on row {i}.')
            norm={str(k).strip().lower():v for k,v in row.items()}
            try:
                day,dist,dur,rpe=validate_run(norm['date'].strip(), norm['distance_km'],norm['duration_min'],norm['rpe'])
                result.append((day,dist,dur,rpe,str(norm.get('notes') or '')[:500],training_load(dur,rpe)))
            except (ValueError,TypeError) as e:
                raise ValueError(f'Invalid CSV line {i}: {e}') from e
        if not result: raise ValueError('CSV has no data rows.')
        return result
    except UnicodeError as e:
        raise ValueError('CSV must be valid UTF-8.') from e


def import_csv(path,rows):
    if not rows: return 0,0
    backup(path)
    added=skipped=0
    with connect(path) as c:
        for day,dist,dur,rpe,notes,load in rows:
            present=c.execute('''SELECT 1 FROM runs WHERE date=? AND distance_km=? AND duration_min=?
                 AND rpe=? AND COALESCE(notes,'')=? LIMIT 1''',(day,dist,dur,rpe,notes)).fetchone()
            if present:
                skipped+=1
            else:
                c.execute('INSERT INTO runs(date,distance_km,duration_min,rpe,notes,session_load) VALUES (?,?,?,?,?,?)',
                          (day,dist,dur,rpe,notes,load))
                added+=1
    return added,skipped


def export_csv(path,table,out):
    if table not in ('runs','wellness'): raise ValueError('Unsupported export table.')
    rows=fetch(path,table)
    headers={'runs':['id','date','distance_km','duration_min','rpe','notes','session_load'],
             'wellness':['id','date','sleep_hours','soreness','energy']}[table]
    with open(out,'w',newline='',encoding='utf-8') as f:
        writer=csv.DictWriter(f,fieldnames=headers)
        writer.writeheader()
        writer.writerows(rows)
    return len(rows)
