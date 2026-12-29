import sys
from collections import defaultdict
from client import capture,connect
from preprocess import read_source,REPAIR,Q,put_csv,put_json

QUERIES={
 'person_count':'MATCH (p:person) RETURN count(p) AS person_count',
 'movie_count':'MATCH (m:movie) RETURN count(m) AS movie_count',
 'vertex_count':'MATCH (n) RETURN count(n) AS vertex_count',
 'produce_count':'MATCH (:person)-[r:produce]->(:movie) RETURN count(r) AS produce_count',
 'original_graph':"MATCH (p:person)-[r:produce]->(m:movie) WHERE m.title='Cloud Atlas' RETURN p,r,m",
 'original_table':"MATCH (p:person)-[:produce]->(m:movie) WHERE m.title='Cloud Atlas' RETURN p.id AS person_id,p.name AS producer,m.title AS movie ORDER BY person_id",
 'find_test_person':'MATCH (p:person {id:900001}) RETURN count(p) AS matches',
 'find_test_movie':'MATCH (m:movie {id:900002}) RETURN count(m) AS matches',
 'find_test_edge':'MATCH (:person {id:900001})-[r:produce]->(:movie {id:900002}) RETURN count(r) AS matches',
 'create_person':"CREATE (p:person {id:900001,name:'Test Producer'}) RETURN p.id AS person_id,p.name AS producer",
 'create_movie':"CREATE (m:movie {id:900002,title:'Graph Database Experiment',tagline:'Temporary test',duration:120}) RETURN m.id AS movie_id,m.duration AS duration",
 'create_edge':"MATCH (p:person {id:900001}), (m:movie {id:900002}) CREATE (p)-[r:produce]->(m) RETURN p.id AS person_id,m.id AS movie_id,count(r) AS edges",
 'match_test':"MATCH (p:person {id:900001})-[r:produce]->(m:movie {id:900002}) RETURN p.id AS person_id,p.name AS producer,m.id AS movie_id,m.title AS title,m.duration AS duration",
 'before_set':"MATCH (p:person {id:900001})-[:produce]->(m:movie {id:900002}) RETURN p.name AS producer,m.duration AS duration",
 'set_values':"MATCH (p:person {id:900001})-[:produce]->(m:movie {id:900002}) SET p.name='Updated Producer',m.duration=150 RETURN p.name AS producer,m.duration AS duration",
 'delete_edge':"MATCH (:person {id:900001})-[r:produce]->(:movie {id:900002}) DELETE r",
 'delete_person':"MATCH (p:person {id:900001}) DELETE p",
 'delete_movie':"MATCH (m:movie {id:900002}) DELETE m",
 'producer_movies':"MATCH (p:person)-[:produce]->(m:movie) RETURN p.id AS person_id,p.name AS producer,count(DISTINCT m.id) AS movie_count ORDER BY movie_count DESC,person_id ASC LIMIT 10",
 'movie_producers':"MATCH (p:person)-[:produce]->(m:movie) RETURN m.id AS movie_id,m.title AS movie_title,count(DISTINCT p.id) AS producer_count ORDER BY producer_count DESC,movie_id ASC LIMIT 10"
}
def independent():
 names={int(r[0]):r[1] for r in read_source('person')[0]}
 for k,(before,after,_) in REPAIR.items():
  assert names[k]==before
  names[k]=after
 titles={int(r[0]):r[1] for r in read_source('movie')[0]}
 by_person,by_movie=defaultdict(set),defaultdict(set)
 for p,m in read_source('produce')[0]:
  p,m=int(p),int(m)
  by_person[p].add(m)
  by_movie[m].add(p)
 people=sorted([[p,names[p],len(v)] for p,v in by_person.items()],key=lambda r:(-r[2],r[0]))[:10]
 movies=sorted([[m,titles[m],len(v)] for m,v in by_movie.items()],key=lambda r:(-r[2],r[0]))[:10]
 put_csv(Q/'Python_制片人前十.csv',people,['person_id','producer','movie_count'])
 put_csv(Q/'Python_电影前十.csv',movies,['movie_id','movie_title','producer_count'])
 return people,movies
def experiment(after=None):
 c=connect()
 def run(k,expected=None,name=None):
  label=name or k
  result=capture(c,label,QUERIES[k])
  if expected is not None and result!=expected:raise ValueError((label,result,expected))
  if after:after(label,QUERIES[k],result)
  return result
 def totals(prefix):
  for k,v in zip(['person_count','movie_count','vertex_count','produce_count'],[665,54,719,60]):
   run(k,[[v]],prefix+k)
 totals('08_')
 run('original_graph')
 run('original_table')
 for k in ['find_test_person','find_test_movie','find_test_edge']:run(k,[[0]],'pre_'+k)
 run('create_person',[[900001,'Test Producer']])
 run('create_movie',[[900002,120]])
 run('create_edge',[[900001,900002,1]])
 run('match_test',[[900001,'Test Producer',900002,'Graph Database Experiment',120]])
 run('before_set',[['Test Producer',120]])
 run('set_values',[['Updated Producer',150]])
 run('before_set',[['Updated Producer',150]],'after_set')
 run('delete_edge')
 run('find_test_edge',[[0]],'after_delete_edge')
 run('delete_person')
 run('delete_movie')
 run('find_test_person',[[0]],'after_delete_person')
 run('find_test_movie',[[0]],'after_delete_movie')
 people,movies=independent()
 run('producer_movies',people)
 run('movie_producers',movies)
 totals('17_')
 put_json(Q/'TuGraph与Python复核.json',dict(person=665,movie=54,produce=60,matching_TOP10=True,test_left=0))
 print('PASS')
if __name__=='__main__':
 if '--csv-only' in sys.argv:independent()
 else:experiment()

