from core.errors import DomainError
from domain import collection,searches


def find(conn,key,*,lock=False):
    q="SELECT * FROM plate_loans WHERE id=%s"+(" FOR UPDATE" if lock else "")
    row=conn.execute(q,(key,)).fetchone()
    if row is None:
        raise DomainError(404,"Plate loan not found")
    return row


def issue(conn,key,body,actor):
    request=searches.find(conn,key,lock=True)
    if request["state"]!="ranked" or actor!=request["requested_by"]:
        raise DomainError(409,"Only the ranking requester may borrow a selected plate")
    plaque=collection.plate(conn,body.plate_code,lock=True)
    candidate=conn.execute(
        "SELECT score FROM plate_candidates WHERE search_id=%s AND plate_code=%s",(key,body.plate_code),
    ).fetchone()
    if candidate is None or candidate["score"] is None or body.checkout_notch!=plaque["archive_notch"]:
        raise DomainError(409,"The candidate mount and original archive notch must match")
    loan=conn.execute(
        "INSERT INTO plate_loans(search_id,plate_code,checkout_notch,borrower) VALUES (%s,%s,%s,%s) RETURNING *",
        (key,body.plate_code,body.checkout_notch,actor),
    ).fetchone()
    conn.execute("UPDATE model_plate_searches SET state='loaned' WHERE id=%s",(key,))
    return loan
