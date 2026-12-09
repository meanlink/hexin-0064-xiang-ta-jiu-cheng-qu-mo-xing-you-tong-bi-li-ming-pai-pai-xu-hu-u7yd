from core.errors import DomainError


def model(conn,code):
    row=conn.execute("SELECT * FROM scale_postboxes WHERE code=%s",(code,)).fetchone()
    if row is None:
        raise DomainError(404,"Scale postbox model not found")
    return row


def plate(conn,code,*,lock=False):
    sql="SELECT * FROM scale_plates WHERE code=%s"+(" FOR UPDATE" if lock else "")
    row=conn.execute(sql,(code,)).fetchone()
    if row is None:
        raise DomainError(404,"Archive plate not found")
    return row


def shelf(conn):
    return conn.execute(
        "SELECT p.*,l.id AS active_loan FROM scale_plates p LEFT JOIN plate_loans l "
        "ON p.code=l.plate_code AND l.state='out' ORDER BY p.code"
    ).fetchall()


def models(conn):
    return conn.execute(
        "SELECT * FROM scale_postboxes ORDER BY code"
    ).fetchall()
