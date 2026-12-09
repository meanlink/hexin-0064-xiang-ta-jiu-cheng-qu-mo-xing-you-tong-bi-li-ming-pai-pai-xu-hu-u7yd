from fastapi import APIRouter,Depends

from core.access import allow
from core.db import transaction
from domain import checkout,collection,records,rubbings,searches
from domain.contracts import Checkout,Code,Proof

router=APIRouter()


@router.get("/plate-shelf")
def shelf(_=Depends(allow())):
    with transaction() as conn:
        return {"plates":collection.shelf(conn)}


@router.post("/scale-postboxes/{code}/plate-search",status_code=202)
def search(code:Code,user=Depends(allow("admin","operator"))):
    with transaction() as conn:
        return searches.queue(conn,code,user["id"])


@router.get("/plate-searches/{key}")
def ranking(key:int,_=Depends(allow())):
    with transaction() as conn:
        return records.candidates(conn,key)


@router.post("/plate-searches/{key}/checkout",status_code=201)
def issue(key:int,body:Checkout,user=Depends(allow("admin","operator"))):
    with transaction() as conn:
        return checkout.issue(conn,key,body,user["id"])


@router.get("/plate-loans/{key}")
def loan(key:int,_=Depends(allow())):
    with transaction() as conn:
        return records.rubbing_log(conn,key)


@router.post("/plate-loans/{key}/rubbings",status_code=201)
def check(key:int,body:Proof,user=Depends(allow("admin"))):
    with transaction() as conn:
        return rubbings.archive(conn,key,body,user["id"])
