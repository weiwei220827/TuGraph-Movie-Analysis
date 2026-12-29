MATCH (p:person)-[:produce]->(m:movie) RETURN m.id AS movie_id,m.title AS movie_title,count(DISTINCT p.id) AS producer_count ORDER BY producer_count DESC,movie_id ASC LIMIT 10
