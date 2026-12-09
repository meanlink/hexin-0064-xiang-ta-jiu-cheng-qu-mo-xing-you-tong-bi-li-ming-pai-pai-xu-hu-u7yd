from domain import checkout,searches


def candidates(conn,key):
    query=searches.find(conn,key)
    items=conn.execute(
        "SELECT * FROM plate_candidates WHERE search_id=%s ORDER BY score DESC NULLS LAST,plate_code",(key,),
    ).fetchall()
    return {"search":query,"candidates":items}


def rubbing_log(conn,key):
    loan=checkout.find(conn,key)
    proofs=conn.execute("SELECT * FROM rubbing_proofs WHERE loan_id=%s ORDER BY id",(key,)).fetchall()
    return {"loan":loan,"proofs":proofs}
