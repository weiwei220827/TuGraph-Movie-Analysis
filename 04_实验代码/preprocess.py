from pathlib import Path
import csv,json,hashlib,re
from collections import Counter,defaultdict
ROOT=Path(__file__).resolve().parents[1]
RAW=ROOT/'01_原始数据'
CLEAN=ROOT/'02_处理后数据'
CODE=ROOT/'04_实验代码'
RECORD=ROOT/'07_实验记录'
Q=ROOT/'05_查询结果'
FIELDS={
 'person':[('id','INT32',False),('name','STRING',False),('born','INT32',True),('poster_image','STRING',True)],
 'movie':[('id','INT32',False),('title','STRING',False),('tagline','STRING',False),('summary','STRING',True),('poster_image','STRING',True),('duration','INT32',False),('rated','STRING',True)]
}
REPAIR={
 521:('Aldo Giuffr?¨','Aldo Giuffré','https://www.cinematografo.it/cast/aldo-giuffre-dzbis2ad'),
 1125:('Michael Pe?±a','Michael Peña','https://www.marvel.com/characters/luis/on-screen'),
 1132:('Sa?ˉd Taghmaoui','Saïd Taghmaoui','https://www.festival-cannes.com/en/p/said-taghmaoui/'),
 2062:('Stellan Skarsg?￥rd','Stellan Skarsgård','https://www.festival-cannes.com/en/p/stellan-skarsgard/')
}
def put_json(p,v):
 p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def put_csv(p,rows,header=None):
 with p.open('w',encoding='utf-8',newline='') as f:
  w=csv.writer(f,lineterminator='\n')
  if header is not None:w.writerow(header)
  w.writerows(rows)
def read_source(name):
 file=RAW/(name+'.csv')
 data=file.read_bytes()
 enc='utf-8-sig'
 try:
  data.decode(enc)
 except UnicodeDecodeError:
  if name!='person':raise
  enc='gb18030'
 with file.open(encoding=enc,newline='') as f:
  rows=list(csv.reader(f,strict=True))
 if name in FIELDS:
  assert rows.pop(0)==['LABEL='+name]
  expected=[f'{p}:{t}'+(':ID' if p=='id' else ':OPTIONAL' if opt else '') for p,t,opt in FIELDS[name]]
  assert rows.pop(0)==expected
 return rows,enc
def integer(x):
 if not re.fullmatch(r'-?\d+',x) or not -(2**31)<=int(x)<2**31:
  raise ValueError(f'Invalid INT32 {x!r}')
 return int(x)
def clean():
 report=[]; corrections=[]; counts={}
 for k, fields in FIELDS.items():
  rows,enc=read_source(k)
  fields_empty=Counter()
  proc=[]
  for line,row in enumerate(rows,3):
   if len(row)!=len(fields): raise ValueError((k,line,len(row)))
   result=[]
   for (fld,typ,opt),value in zip(fields,row):
    if not value:
     fields_empty[fld]+=1
     if typ=='INT32' and not opt:raise ValueError((k,line,fld))
     result.append(None if opt else '')
    else:
     result.append(integer(value) if typ=='INT32' else value)
   if k=='person' and result[0] in REPAIR:
    old,fixed,src=REPAIR[result[0]]
    assert result[1]==old,(line,result[1],old)
    corrections.append([result[0],line,old,fixed,src])
    result[1]=fixed
   proc.append(result)
  ids={r[0] for r in proc}
  name_col=1
  assert all(r[name_col] and '\ufffd' not in r[name_col] for r in proc)
  assert len(ids)==len(rows),(k,len(rows)-len(ids))
  counts[k]=ids
  put_csv(CLEAN/(k+'.csv'),proc)
  # JSON lines retain empty required strings separately from NULL optional columns.
  (CLEAN/(k+'.jsonl')).write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in proc),encoding='utf-8')
  report.append([k,len(rows),enc,len(rows)-len(ids),0,0,json.dumps(fields_empty,ensure_ascii=False),
   hashlib.sha256((RAW/(k+'.csv')).read_bytes()).hexdigest()])
 rows,enc=read_source('produce')
 edges=[tuple(integer(v) for v in r) for r in rows if len(r)==2]
 assert len(edges)==len(rows)
 repeated=len(edges)-len(set(edges))
 dangling=sum(p not in counts['person'] or m not in counts['movie'] for p,m in edges)
 assert repeated==dangling==0
 put_csv(CLEAN/'produce.csv',edges)
 (CLEAN/'produce.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in edges))
 report.append(['produce',len(edges),enc,0,repeated,dangling,'{}',hashlib.sha256((RAW/'produce.csv').read_bytes()).hexdigest()])
 put_csv(RECORD/'数据质量检查.csv',report,['label','rows','encoding','duplicate_pk','duplicate_edges','missing_endpoints','empty_fields','sha256'])
 put_csv(RECORD/'姓名修正逐条记录.csv',corrections,['id','logical_source_line','decoded_source','repaired_name','evidence'])
 schema=[dict(label=k,type='VERTEX',primary='id',properties=[dict(name=f,type=t,optional=o) for f,t,o in fields]) for k,fields in FIELDS.items()]
 schema.append(dict(label='produce',type='EDGE',constraints=[['person','movie']],properties=[]))
 files=[dict(path=f'../02_处理后数据/{k}.jsonl',format='JSON',label=k,columns=[f for f,t,o in fields]) for k,fields in FIELDS.items()]
 files.append({'path':'../02_处理后数据/produce.jsonl','format':'JSON','label':'produce','columns':['SRC_ID','DST_ID'],'SRC_ID':'person','DST_ID':'movie'})
 put_json(CODE/'schema.json',{'schema':schema})
 put_json(CODE/'import.json',{'schema':schema,'files':files})
 print({row[0]:row[1] for row in report},'repairs:',len(corrections))
 return report

if __name__=='__main__':
 clean()

