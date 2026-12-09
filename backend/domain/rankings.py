from core.errors import DomainError
from domain import collection,pair_features,pair_ranker,searches


def evaluate(conn,key):
    request=searches.find(conn,key,lock=True)
    if request["state"]!="queued":
        raise DomainError(409,"Candidate search no longer awaits ranking")
    box=collection.model(conn,request["model_code"])
    history=conn.execute("SELECT * FROM plate_comparisons ORDER BY code LIMIT 240").fetchall()
    if len(history)<16:
        raise DomainError(409,"Insufficient known archive comparisons")
    model=pair_ranker.fit(history)
    ranked=0
    for plaque in collection.shelf(conn):
        issue=pair_features.constraint(box,plaque)
        score=None if issue else pair_ranker.score(model,pair_features.placement(box,plaque))
        ranked+=score is not None
        conn.execute(
            "INSERT INTO plate_candidates(search_id,plate_code,score,rejection) VALUES (%s,%s,%s,%s)",
            (key,plaque["code"],score,issue),
        )
    conn.execute("UPDATE model_plate_searches SET state='ranked' WHERE id=%s",(key,))
    return {"search_id":key,"historical_comparisons":len(history),"ranked":ranked}
