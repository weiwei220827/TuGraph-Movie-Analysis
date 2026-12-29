import json
from client import *
from preprocess import CODE
def cy(v):return json.dumps(v,ensure_ascii=False,separators=(',',':'))
def import_all(resume=False):
 c=connect()
 res=c.query("CALL dbms.graph.listGraphs()",graph='default')
 cfg=json.loads((CODE/'import.json').read_text())
 if not resume:
  if any(r[0]==GRAPH for r in res['result']):
   raise RuntimeError('movie_graph already exists. Check previous import before retrying.')
  capture(c,'01_graph_create',"CALL dbms.graph.createGraph('movie_graph', 'Film producer course experiment', 1)",'default')
  for thing in cfg['schema']:
   lab=thing['label']
   if thing['type']=='VERTEX':
    fields=[v for p in thing['properties'] for v in [p['name'],p['type'].lower(),p['optional']]]
    args=[lab,thing['primary'],*fields]
    q='CALL db.createVertexLabel('+','.join(map(cy,args))+')'
   else:
    q='CALL db.createEdgeLabel('+cy(lab)+','+cy(cy(thing['constraints']))+')'
   capture(c,'02_schema_'+lab,q)
  capture(c,'03_schema_info',"CALL dbms.graph.getGraphSchema()")
 for f in cfg['files']:
  lab=f['label']
  source=(CODE/f['path']).resolve()
  data=[json.loads(row) for row in source.read_text().splitlines()]
  if lab=='produce':
   read='MATCH (p:person)-[:produce]->(m:movie) RETURN p.id,m.id'
  else:
   read='MATCH (n:'+lab+') RETURN '+','.join('n.'+col for col in f['columns'])
  existing=c.query(read)['result']
  expected={tuple(r) for r in data}
  present={tuple(r) for r in existing}
  assert present<=expected and len(present)==len(existing),(lab,'unexpected pre-existing row')
  statements=[]
  for row in data:
   if tuple(row) in present:continue
   if lab=='produce':
    pid,mid=row
    stmt=f'MATCH (p:person {{id:{pid}}}), (m:movie {{id:{mid}}}) CREATE (p)-[r:produce]->(m) RETURN count(r) AS inserted'
   else:
    props=','.join(col+':'+cy(value) for col,value in zip(f['columns'],row) if value is not None)
    stmt='CREATE (n:'+lab+' {'+props+'}) RETURN count(n) AS inserted'
   assert c.query(stmt)['result']==[[1]]
   statements.append(stmt+';')
  actual=c.query(read)['result']
  assert len(actual)==len(data) and {tuple(r) for r in actual}==expected,(lab,'full content check failed')
  (Q/(f'04_import_{lab}.cypher')).write_text('\n'.join(statements)+'\n')
  put_json(Q/(f'04_import_{lab}.json'),dict(label=lab,source=f['path'],inserted=len(data),verified_preexisting=len(existing),newly_inserted=len(statements),verified=True))
  print(lab,len(actual),'verified',flush=True)
if __name__=='__main__':import_all('--resume' in __import__('sys').argv)
