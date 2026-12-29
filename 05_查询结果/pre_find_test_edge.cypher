MATCH (:person {id:900001})-[r:produce]->(:movie {id:900002}) RETURN count(r) AS matches
