import hashlib, json, time, secrets, random, threading, os, re, unicodedata
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import urlparse,parse_qs
ROOT=Path(__file__).parent; BANK=json.loads((ROOT/'bank.json').read_text()); rooms={}; mutex=threading.RLock()
def norm(s): return ''.join(c for c in unicodedata.normalize('NFKD',s.lower().replace('junior','jr')) if c.isascii() and c.isalnum())
def match(q,s):
 n=norm(s); return next((a for a in q['a'] if n and n in [norm(a[0]),*[norm(x) for x in (a[2] if len(a)>2 else [])]]),None)
def advance(r):
 r['round']+=1; r['answers']={}; r['phase']='ask'; r['deadline']=time.time()+25
 if r['round']==7:r['phase']='done'
def tick(r):
 if r['phase']=='ask' and (time.time()>=r['deadline'] or len(r['answers'])==len(r['players'])):
  r['phase']='reveal'; r['deadline']=time.time()+8
  for p in r['players']:
   a=r['answers'].setdefault(p,{'answer':'—','points':0}); r['players'][p]['score']+=a['points']
  r['history'].append({'question':BANK[r['questions'][r['round']]]['q'],'answers':dict(r['answers'])})
 elif r['phase']=='reveal' and time.time()>=r['deadline']:advance(r)
def public(p):return hashlib.sha256(p.encode()).hexdigest()[:16]
def view(r,p):
 tick(r); q=BANK[r['questions'][r['round']]] if r['phase'] in ('ask','reveal') else None
 return {'code':r['code'],'host':r['host']==p,'me':public(p),'phase':r['phase'],'round':r['round'],'remaining':max(0,r['deadline']-time.time()),'players':[{'id':public(k),**v,'locked':k in r['answers']} for k,v in r['players'].items()],'question':q['q'] if q else '', 'category':q['cat'] if q else '', 'answers':{public(k):v for k,v in r['answers'].items()} if r['phase']=='reveal' else {},'history':[{'question':h['question'],'answers':{public(k):v for k,v in h['answers'].items()}} for h in r['history']] if r['phase']=='done' else [],'locked':p in r['answers']}
class H(BaseHTTPRequestHandler):
 def reply(self,obj,status=200):
  self.send_response(status);self.send_header('Content-Type','application/json');self.send_header('Cache-Control','no-store');self.end_headers();self.wfile.write(json.dumps(obj).encode())
 def log_message(self,format,*args):
  pass
 def do_GET(self):
  u=urlparse(self.path)
  if u.path=='/api/state':
   a=parse_qs(u.query); self.action('state',{k:v[0] for k,v in a.items()});return
  f={'/':'index.html','/solo.html':'solo.html'}.get(u.path)
  if not f:self.send_error(404);return
  self.send_response(200);self.send_header('Content-Type','text/html; charset=utf-8');self.end_headers();self.wfile.write((ROOT/f).read_bytes())
 def do_POST(self):
  try:
   size=int(self.headers.get('Content-Length','0'));assert 0<size<10000
   self.action(self.path.removeprefix('/api/'),json.loads(self.rfile.read(size)))
  except Exception:self.reply({'error':'Invalid request'},400)
 def action(self,op,a):
  with mutex:
   now=time.time()
   for k in list(rooms):
    if now-rooms[k]['updated']>7200:del rooms[k]
   if op in ('create','join'):
    name=str(a.get('name','')).strip()[:16]
    if not name:return self.reply({'error':'Enter your name'},400)
    if op=='create':
     if len(rooms)>=1000:return self.reply({'error':'Server busy'},503)
     code=''.join(secrets.choice('ABCDEFGHJKLMNPQRSTUVWXYZ23456789') for _ in range(5))
     while code in rooms:code=''.join(secrets.choice('ABCDEFGHJKLMNPQRSTUVWXYZ23456789') for _ in range(5))
     r=rooms[code]={'code':code,'host':None,'players':{},'phase':'lobby','round':-1,'deadline':0,'answers':{},'questions':[],'history':[],'updated':now}
    else:
     r=rooms.get(str(a.get('code','')).upper())
     if not r or r['phase']!='lobby' or len(r['players'])>=12:return self.reply({'error':'Room unavailable or already started'},400)
    p=secrets.token_urlsafe(18);r['players'][p]={'name':name,'score':0};r['host']=r['host'] or p
    return self.reply({'code':r['code'],'token':p})
   r=rooms.get(str(a.get('code','')).upper());p=a.get('token')
   if not r or p not in r['players']:return self.reply({'error':'Room expired. Rejoin or create another.'},404)
   r['updated']=now;tick(r)
   if op=='start' and p==r['host'] and r['phase'] in ('lobby','done'):
    if len(r['players'])<2:return self.reply({'error':'Invite at least one friend first'},400)
    r['questions']=random.sample(range(len(BANK)),7);r['round']=-1;r['history']=[]
    for v in r['players'].values():v['score']=0
    advance(r)
   elif op=='answer' and r['phase']=='ask' and p not in r['answers'] and a.get('round')==r['round']:
    s=str(a.get('answer','')).strip()[:100];m=match(BANK[r['questions'][r['round']]],s)
    if s and not m:return self.reply({'error':'Not recognised. Try another answer.'},400)
    r['answers'][p]={'answer':m[0] if m else '—','points':m[1] if m else 0}
   elif op=='next' and p==r['host'] and r['phase']=='reveal':advance(r)
   return self.reply(view(r,p))
if __name__=='__main__':ThreadingHTTPServer(('0.0.0.0',int(os.environ.get('PORT',8000))),H).serve_forever()
