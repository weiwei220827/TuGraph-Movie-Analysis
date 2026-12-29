MATCH (p:person {id:900001})-[:produce]->(m:movie {id:900002}) RETURN p.name AS producer,m.duration AS duration
