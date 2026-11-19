"""Study Manner: serverless Python API for Vercel, with local SQLite fallback."""
import hashlib, hmac, json, os, secrets, sqlite3
from datetime import datetime, timedelta, timezone
from http import cookies
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse, parse_qs

ROOT = Path(__file__).resolve().parent.parent
DATABASE_URL = os.getenv('DATABASE_URL', '')
LOCAL_DB = Path(os.getenv('STUDY_DB', ROOT / 'study_manner.db'))
try:
    import psycopg
    from psycopg.rows import dict_row
    INTEGRITY = (sqlite3.IntegrityError, psycopg.IntegrityError)
except ImportError:
    psycopg = None
    INTEGRITY = (sqlite3.IntegrityError,)

def now(): return datetime.now(timezone.utc).isoformat(timespec='seconds')
def date(v):
    try:
        d = datetime.fromisoformat(str(v).replace('Z','+00:00'))
        if d.tzinfo is None: raise ValueError()
        return d.astimezone(timezone.utc).isoformat(timespec='seconds')
    except (ValueError,TypeError): raise ValueError('Enter a valid date and time.')
def text(v, name):
    v = str(v or '').strip()
    if not v or len(v)>160: raise ValueError(name+' is required and must be at most 160 characters.')
    return v
def number(v, name, minval=0, maxval=10080):
    if isinstance(v,bool) or not str(v).isdigit() or not minval <= int(v) <= maxval: raise ValueError(name+' must be a valid whole number.')
    return int(v)
def password_hash(password,salt): return hashlib.pbkdf2_hmac('sha256',password.encode(),bytes.fromhex(salt),310000).hex()
def token_hash(token): return hashlib.sha256(token.encode()).hexdigest()

class Postgres:
    def __init__(self):
        if not psycopg: raise RuntimeError('PostgreSQL driver is unavailable.')
        self.db=psycopg.connect(DATABASE_URL,row_factory=dict_row,connect_timeout=10,prepare_threshold=None)
    def __enter__(self): self.db.__enter__(); return self
    def __exit__(self,*args):
        try: return self.db.__exit__(*args)
        finally: self.db.close()
    def execute(self,sql,params=()):
        sql=sql.replace('?','%s')
        if 'INSERT OR IGNORE INTO reminders' in sql:
            sql=sql.replace('INSERT OR IGNORE INTO reminders','INSERT INTO reminders')+' ON CONFLICT (task_id) DO NOTHING'
        return self.db.execute(sql,params)

def conn():
    if DATABASE_URL: return Postgres()
    if os.getenv('VERCEL'): raise RuntimeError('DATABASE_URL is not configured.')
    db=sqlite3.connect(LOCAL_DB,timeout=15); db.row_factory=sqlite3.Row; db.execute('PRAGMA foreign_keys=ON'); return db

def init_local():
    schema=(ROOT/'schema.sql').read_text(encoding='utf8').replace('BIGSERIAL PRIMARY KEY','INTEGER PRIMARY KEY').replace('BIGINT','INTEGER')
    with conn() as db: db.executescript(schema)

def issue_due(db,uid):
    current=now(); threshold=(datetime.now(timezone.utc)+timedelta(hours=24)).isoformat(timespec='seconds')
    db.execute('''INSERT OR IGNORE INTO reminders(task_id,user_id,created_at)
      SELECT id,user_id,? FROM tasks WHERE user_id=? AND deleted=0 AND reminder_enabled=1
      AND status IN ('Pending','In Progress') AND deadline>? AND deadline<=?''',(current,uid,current,threshold))
    db.execute("UPDATE tasks SET status='Overdue',crossed=1 WHERE user_id=? AND deleted=0 AND crossed=0 AND status IN ('Pending','In Progress') AND deadline<=?",(uid,current))

def owned(db,table,ident,uid,extra=''):
    if table not in ('subjects','tasks','study_sessions'): raise ValueError('Invalid request.')
    row=db.execute(f'SELECT * FROM {table} WHERE id=? AND user_id=? {extra}',(ident,uid)).fetchone()
    if not row: raise ValueError('Record not found in your account.')
    return row

class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args): pass
    def reply(self,data,status=200,cookie=None):
        body=json.dumps(data).encode(); self.send_response(status);self.send_header('Content-Type','application/json; charset=utf-8');self.send_header('Content-Length',str(len(body)));self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff')
        if cookie:self.send_header('Set-Cookie',cookie+('; Secure' if os.getenv('VERCEL') or os.getenv('STUDY_SECURE_COOKIE')=='1' else ''))
        self.end_headers();self.wfile.write(body)
    def body(self):
        size=int(self.headers.get('Content-Length','0'))
        if size>20000: raise ValueError('Request is too large.')
        data=json.loads(self.rfile.read(size) or b'{}')
        if not isinstance(data,dict):raise ValueError('Invalid request.')
        return data
    def user(self,db):
        jar=cookies.SimpleCookie()
        try: jar.load(self.headers.get('Cookie','')); token=jar['session'].value
        except (KeyError,cookies.CookieError): return None
        return db.execute('SELECT u.id,u.name,u.email FROM logins l JOIN users u ON u.id=l.user_id WHERE l.token_hash=? AND l.expires>?',(token_hash(token),now())).fetchone()
    def do_GET(self): self.handle_api('GET')
    def do_POST(self): self.handle_api('POST')
    def do_PUT(self): self.handle_api('PUT')
    def do_DELETE(self): self.handle_api('DELETE')
    def handle_api(self,method):
        u=urlparse(self.path)
        if method=='GET' and u.path in ('/','/index.html','/app.js','/style.css'):
            name='index.html' if u.path=='/' else u.path[1:]; body=(ROOT/'public'/name).read_bytes(); self.send_response(200);self.send_header('Content-Type',{'html':'text/html','js':'text/javascript','css':'text/css'}[name.rsplit('.',1)[-1]]+'; charset=utf-8');self.send_header('Content-Length',str(len(body)));self.end_headers();self.wfile.write(body);return
        route=parse_qs(u.query).get('route',[''])[0].strip('/') if u.path=='/api/index' else u.path.removeprefix('/api/').strip('/')
        if os.getenv('VERCEL') and not DATABASE_URL: return self.reply({'error':'Database not configured. Add DATABASE_URL in Vercel.'},503)
        try:
            origin=self.headers.get('Origin')
            if method!='GET' and origin and urlparse(origin).netloc != self.headers.get('Host'): return self.reply({'error':'Invalid request origin.'},403)
            data=self.body() if method in ('POST','PUT') else {}
            with conn() as db:
                if route=='register' and method=='POST':
                    name=text(data.get('name'),'Name');email=text(data.get('email'),'Email').lower();pw=str(data.get('password',''))
                    if '@' not in email or len(pw)<8: raise ValueError('Enter a valid email and a password of at least 8 characters.')
                    salt=secrets.token_hex(16)
                    try:db.execute('INSERT INTO users(name,email,salt,password_hash) VALUES(?,?,?,?)',(name,email,salt,password_hash(pw,salt)))
                    except INTEGRITY: raise ValueError('An account with that email already exists.')
                    return self.reply({'message':'Account created. Please sign in.'},201)
                if route=='login' and method=='POST':
                    email=str(data.get('email','')).strip().lower();pw=str(data.get('password',''));u=db.execute('SELECT * FROM users WHERE email=?',(email,)).fetchone()
                    if not u or not hmac.compare_digest(password_hash(pw,u['salt']),u['password_hash']):return self.reply({'error':'Invalid email or password.'},401)
                    token=secrets.token_urlsafe(32);expires=(datetime.now(timezone.utc)+timedelta(days=7)).isoformat(timespec='seconds');db.execute('INSERT INTO logins(token_hash,user_id,expires) VALUES(?,?,?)',(token_hash(token),u['id'],expires))
                    return self.reply({'name':u['name']},cookie='session='+token+'; HttpOnly; SameSite=Strict; Path=/; Max-Age=604800')
                user=self.user(db)
                if not user:return self.reply({'error':'Please sign in.'},401)
                uid=user['id'];issue_due(db,uid)
                if route=='logout' and method=='POST':
                    jar=cookies.SimpleCookie();jar.load(self.headers.get('Cookie',''));db.execute('DELETE FROM logins WHERE token_hash=?',(token_hash(jar['session'].value),));return self.reply({'ok':True},cookie='session=; HttpOnly; SameSite=Strict; Path=/; Max-Age=0')
                if route=='state' and method=='GET':
                    subjects=[dict(r) for r in db.execute('SELECT id,name FROM subjects WHERE user_id=? ORDER BY name',(uid,))]
                    tasks=[dict(r) for r in db.execute('SELECT t.*,s.name subject FROM tasks t JOIN subjects s ON s.id=t.subject_id WHERE t.user_id=? AND t.deleted=0 ORDER BY t.deadline',(uid,))]
                    sessions=[dict(r) for r in db.execute('SELECT x.*,s.name subject,t.title task_title FROM study_sessions x JOIN subjects s ON s.id=x.subject_id LEFT JOIN tasks t ON t.id=x.task_id WHERE x.user_id=? ORDER BY x.starts_at',(uid,))]
                    reminders=[dict(r) for r in db.execute('SELECT r.id,r.created_at,r.read_at,t.title,t.deadline FROM reminders r JOIN tasks t ON t.id=r.task_id WHERE r.user_id=? AND t.deleted=0 ORDER BY r.created_at DESC',(uid,))]
                    return self.reply({'user':dict(user),'subjects':subjects,'tasks':tasks,'sessions':sessions,'reminders':reminders})
                parts=route.split('/');kind=parts[0];ident=number(parts[1],'ID',1,2147483647) if len(parts)>1 else None
                if kind=='subjects':
                    if method=='POST':
                        try:db.execute('INSERT INTO subjects(user_id,name) VALUES(?,?)',(uid,text(data.get('name'),'Subject')))
                        except INTEGRITY:raise ValueError('That subject already exists.')
                    elif method=='DELETE' and ident:
                        owned(db,'subjects',ident,uid)
                        if db.execute('SELECT 1 FROM tasks WHERE subject_id=? UNION ALL SELECT 1 FROM study_sessions WHERE subject_id=? LIMIT 1',(ident,ident)).fetchone():raise ValueError('This subject has linked work and cannot be deleted.')
                        db.execute('DELETE FROM subjects WHERE id=? AND user_id=?',(ident,uid))
                    else:return self.reply({'error':'Not found.'},404)
                elif kind=='tasks':
                    if method in ('POST','PUT'):
                        old=owned(db,'tasks',ident,uid,'AND deleted=0') if method=='PUT' else None
                        title=text(data.get('title'),'Title');subject=number(data.get('subject_id'),'Subject',1,2147483647);owned(db,'subjects',subject,uid)
                        task_type=data.get('kind','Assignment');priority=data.get('priority','Medium');deadline=date(data.get('deadline'));status=data.get('status','Pending') if old else 'Pending'
                        if task_type not in ('Assignment','Exam','Other') or priority not in ('Low','Medium','High') or status not in ('Pending','In Progress','Completed','Cancelled','Overdue'):raise ValueError('Invalid task details.')
                        allowed={'Pending':['In Progress','Cancelled'],'In Progress':['Completed','Cancelled'],'Overdue':['In Progress','Cancelled'],'Completed':[],'Cancelled':[]}
                        if old and status!=old['status'] and status not in allowed[old['status']]:raise ValueError('That task status change is not allowed.')
                        enabled=1 if data.get('reminder_enabled') else 0
                        if old:
                            crossed=0 if deadline!=old['deadline'] else old['crossed']
                            db.execute('UPDATE tasks SET title=?,subject_id=?,kind=?,priority=?,deadline=?,status=?,reminder_enabled=?,crossed=? WHERE id=? AND user_id=?',(title,subject,task_type,priority,deadline,status,enabled,crossed,ident,uid))
                        else:db.execute('INSERT INTO tasks(user_id,title,subject_id,kind,priority,deadline,status,reminder_enabled,created_at) VALUES(?,?,?,?,?,?,?,?,?)',(uid,title,subject,task_type,priority,deadline,status,enabled,now()))
                        issue_due(db,uid)
                    elif method=='DELETE' and ident:
                        owned(db,'tasks',ident,uid,'AND deleted=0');db.execute('UPDATE tasks SET deleted=1 WHERE id=? AND user_id=?',(ident,uid))
                    else:return self.reply({'error':'Not found.'},404)
                elif kind=='sessions':
                    if method in ('POST','PUT'):
                        if method=='PUT':owned(db,'study_sessions',ident,uid)
                        title=text(data.get('title'),'Title');subject=number(data.get('subject_id'),'Subject',1,2147483647);owned(db,'subjects',subject,uid);task=data.get('task_id') or None
                        if task:
                            task=number(task,'Task',1,2147483647);t=owned(db,'tasks',task,uid,'AND deleted=0')
                            if t['subject_id']!=subject:raise ValueError('Linked task must belong to the selected subject.')
                        start=date(data.get('starts_at'));planned=number(data.get('planned_minutes'),'Planned minutes',1);actual=data.get('actual_minutes');actual=None if actual in ('',None) else number(actual,'Actual minutes')
                        if method=='POST':db.execute('INSERT INTO study_sessions(user_id,title,subject_id,task_id,starts_at,planned_minutes,actual_minutes) VALUES(?,?,?,?,?,?,?)',(uid,title,subject,task,start,planned,actual))
                        else:db.execute('UPDATE study_sessions SET title=?,subject_id=?,task_id=?,starts_at=?,planned_minutes=?,actual_minutes=? WHERE id=? AND user_id=?',(title,subject,task,start,planned,actual,ident,uid))
                    elif method=='DELETE' and ident:owned(db,'study_sessions',ident,uid);db.execute('DELETE FROM study_sessions WHERE id=? AND user_id=?',(ident,uid))
                    else:return self.reply({'error':'Not found.'},404)
                elif kind=='reminders' and method=='PUT' and ident:db.execute('UPDATE reminders SET read_at=? WHERE id=? AND user_id=?',(now(),ident,uid))
                else:return self.reply({'error':'Not found.'},404)
                return self.reply({'ok':True})
        except (ValueError,TypeError,json.JSONDecodeError) as e:return self.reply({'error':str(e) or 'Invalid request.'},400)
        except Exception as e:
            print('API error:',type(e).__name__,flush=True)
            return self.reply({'error':'The service could not complete this request. Check the database configuration.'},500)

handler=Handler
if __name__=='__main__':
    if not DATABASE_URL:init_local()
    print('Study Manner running at http://127.0.0.1:8000',flush=True)
    ThreadingHTTPServer(('127.0.0.1',8000),Handler).serve_forever()
