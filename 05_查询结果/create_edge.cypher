MATCH (p:person {id:900001}), (m:movie {id:900002}) CREATE (p)-[r:produce]->(m) RETURN p.id AS person_id,m.id AS movie_id,count(r) AS edges
