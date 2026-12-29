MATCH (:person)-[r:produce]->(:movie) RETURN count(r) AS produce_count
