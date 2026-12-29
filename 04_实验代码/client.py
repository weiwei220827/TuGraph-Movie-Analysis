import json
import os
import secrets
from pathlib import Path
from urllib.request import Request,urlopen
from urllib.error import HTTPError
from preprocess import ROOT,Q,put_csv,put_json
URL=os.environ.get('TUGRAPH_URL','http://127.0.0.1:17070')
GRAPH='movie_graph'
SECRET=ROOT/'.runtime/admin'
class Client:
 def __init__(self):
  self.token=None
 def request(self,method,path,data=None,sensitive=False):
  headers={'Content-Type':'application/json','Accept':'application/json'}
  if self.token:headers['Authorization']='Bearer '+self.token
  req=Request(URL+path,None if data is None else json.dumps(data,ensure_ascii=True).encode(),headers,method=method)
  try:
   with urlopen(req,timeout=35) as r:
    body=r.read()
    return json.loads(body) if body else {}
  except HTTPError as e:
   body='' if sensitive else e.read().decode(errors='replace')[:1500]
   raise RuntimeError(f'{method} {path}: HTTP {e.code} {body}') from None
 def login(self,password):
  self.token=None
  res=self.request('POST','/login',{'user':'admin','password':password},sensitive=True)
  self.token=res['jwt']
  return bool(res['default_password'])
 def query(self,stmt,graph=GRAPH):
  return self.request('POST','/cypher',dict(graph=graph,script=stmt))
def connect():
 c=Client()
 if not SECRET.exists():
  initial=os.environ['TUGRAPH_INITIAL_PASSWORD']
  if not c.login(initial):raise RuntimeError('Expected a fresh instance before initializing password')
  new='Tg!'+secrets.token_urlsafe(27)
  temp=SECRET.with_suffix('.pending')
  if temp.exists():
   new=temp.read_text().strip()
  else:
   fd=os.open(temp,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
   with os.fdopen(fd,'w') as f:f.write(new+'\n')
  c.request('POST','/cypher',dict(graph='default',script='CALL dbms.security.changePassword('+json.dumps(initial)+','+json.dumps(new)+')'),sensitive=True)
  temp.replace(SECRET)
  try:
   c.login(initial)
  except RuntimeError:
   pass
  else:
   raise RuntimeError('Initial password is still usable')
 assert not c.login(SECRET.read_text().strip())
 return c
def capture(c,key,q,graph=GRAPH):
 r=c.query(q,graph)
 if not isinstance(r,dict) or 'result' not in r:raise RuntimeError((key,r))
 cols=[x['name'] for x in r.get('header',[])]
 rows=r['result']
 put_json(Q/(key+'.json'),{'graph':graph,'cypher':q,**r})
 if cols:put_csv(Q/(key+'.csv'),rows,cols)
 (Q/(key+'.cypher')).write_text(q+'\n',encoding='utf-8')
 print(key,rows if len(rows)<5 else f'{len(rows)} rows',flush=True)
 return rows

