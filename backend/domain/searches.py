from core.errors import DomainError
from core.jobs import enqueue
from domain.collection import model


def find(conn,key,*,lock=False):
    query="SELECT * FROM model_plate_searches WHERE id=%s"+(" FOR UPDATE" if lock else "")
    row=conn.execute(query,(key,)).fetchone()
    if row is None:
        raise DomainError(404,"Plate search not found")
    return row


def queue(conn,code,actor):
    model(conn,code)
    row=conn.execute(
        "INSERT INTO model_plate_searches(model_code,requested_by) VALUES (%s,%s) RETURNING id",(code,actor)
    ).fetchone()
    job=enqueue(conn,"archive-plate-ranking",{"search_id":row["id"]})
    conn.execute("UPDATE model_plate_searches SET job_id=%s WHERE id=%s",(job["id"],row["id"]))
    return {"search_id":row["id"],"job":job}
