MATCH (p:person)-[:produce]->(m:movie) RETURN p.id AS person_id,p.name AS producer,count(DISTINCT m.id) AS movie_count ORDER BY movie_count DESC,person_id ASC LIMIT 10
