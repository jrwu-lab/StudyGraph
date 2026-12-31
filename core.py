from pathlib import Path
import hashlib, secrets, sqlite3, json, os, time
from contextlib import contextmanager
from datetime import datetime, date, timedelta
ROOT=Path(__file__).resolve().parent
DATA=ROOT/os.environ.get('STUDY_DATA','data')
DATA.mkdir(parents=True,exist_ok=True)
DB=DATA/'study.sqlite'
MODELS=Path(os.environ.get('STUDY_MODELS',ROOT/'models'))
def uid():
    return secrets.token_hex(12)
def pack(o):
    return json.dumps(o,ensure_ascii=False,separators=(',',':'))
def digest(s):
    return hashlib.sha256(s.encode()).hexdigest()
@contextmanager
def conn():
    c=sqlite3.connect(DB,timeout=30)
    c.row_factory=sqlite3.Row
    c.execute('pragma foreign_keys=on')
    try:
        with c:
            yield c
    finally:
        c.close()
def init():
    with conn() as c:
        c.execute('pragma journal_mode=WAL')
        c.executescript("""
        create table if not exists users(id integer primary key,name text unique collate nocase,pw text);
        create table if not exists sessions(token text primary key,user integer,expires int);
        create table if not exists docs(id text primary key,owner int,name text,sha text,ext text,subject text,
         suggested text default '',reasons text default '[]',state text default 'queued',progress int default 0,
         total int default 0,created real,err text default '', unique(owner,sha));
        create table if not exists cards(id text primary key,doc text references docs(id) on delete cascade,
         pos int,title text,section text,loc text,body text,imgs text,tags text,hint text,quality real,vec blob,edited int default 0);
        create index if not exists docitems on cards(doc,pos);
        create table if not exists personal(user int,card text references cards(id) on delete cascade,
         note text default '',star int default 0,wrong int default 0,due text default '',streak int default 0,
         primary key(user,card));
        create table if not exists history(id integer primary key,user int,card text references cards(id) on delete cascade,
          result text,created real);
        create table if not exists tasks(id text primary key,user int,title text,day text,done int default 0,card text references cards(id) on delete cascade);
        create table if not exists image_rotation(
          user integer references users(id) on delete cascade,card text references cards(id) on delete cascade,
          idx integer,angle integer check(angle in (90,180,270)),primary key(user,card,idx));
        create table if not exists invites(id text primary key,doc text references docs(id) on delete cascade,
          token text unique,expires real,member int,created real);
        """)
    from study import initialize
    initialize()
def getdoc(key):
    with conn() as c:
        row=c.execute('select * from docs where id=?',(key,)).fetchone()
        if row:return dict(row)
def visible(user,c):
    return [dict(r) for r in c.execute("""select d.*,u.name author from docs d left join users u on u.id=d.owner
        where d.owner=? or d.id in (select doc from invites where member=? and expires>?)
        order by d.created""",(user,user,time.time()))]
def allowed(c,user):
    return [d['id'] for d in visible(user,c)]
def marks(seq):
    return ','.join('?' for _ in seq) or 'NULL'
