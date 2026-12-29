MATCH (p:person)-[:produce]->(m:movie) WHERE m.title='Cloud Atlas' RETURN p.id AS person_id,p.name AS producer,m.title AS movie ORDER BY person_id
