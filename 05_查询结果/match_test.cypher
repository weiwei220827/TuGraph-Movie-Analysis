MATCH (p:person {id:900001})-[r:produce]->(m:movie {id:900002}) RETURN p.id AS person_id,p.name AS producer,m.id AS movie_id,m.title AS title,m.duration AS duration
