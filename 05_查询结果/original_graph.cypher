MATCH (p:person)-[r:produce]->(m:movie) WHERE m.title='Cloud Atlas' RETURN p,r,m
