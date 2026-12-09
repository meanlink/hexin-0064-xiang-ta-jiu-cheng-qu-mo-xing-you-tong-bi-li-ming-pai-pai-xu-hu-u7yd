from core.errors import DomainError
from domain import checkout,searches


def archive(conn,key,body,actor):
    loan=checkout.find(conn,key,lock=True)
    if loan["state"]!="out" or loan["borrower"]==actor:
        raise DomainError(409,"Only an independent archivist can receive a circulating plate")
    okay=body.notch_read==loan["checkout_notch"] and body.legibility>=0.8 and not body.mirrored
    proof=conn.execute(
        "INSERT INTO rubbing_proofs(loan_id,inspector,notch_read,legibility,mirrored,accepted) "
        "VALUES (%s,%s,%s,%s,%s,%s) RETURNING *",
        (key,actor,body.notch_read,body.legibility,body.mirrored,okay),
    ).fetchone()
    if okay:
        searches.find(conn,loan["search_id"],lock=True)
        conn.execute("UPDATE plate_loans SET state='returned' WHERE id=%s",(key,))
        conn.execute("UPDATE model_plate_searches SET state='closed' WHERE id=%s",(loan["search_id"],))
    return proof
