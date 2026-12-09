from fastapi import APIRouter, Depends, Query, Response

from core.access import allow
from core.db import transaction
from domain import checkout, collection, interchange, records, rubbings, searches
from domain.contracts import Checkout, Code, InterchangeOrderRequest, Proof

router=APIRouter()


@router.get("/plate-shelf")
def shelf(_=Depends(allow())):
    with transaction() as conn:
        return {"plates":collection.shelf(conn)}


@router.get("/scale-postboxes")
def postboxes(_=Depends(allow())):
    with transaction() as conn:
        return {"models":collection.models(conn)}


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


def _create_interchange(body:InterchangeOrderRequest,user,response:Response):
    payload,replayed=interchange.submit_order(
        body.order_no,body.main_model_code,body.secondary_model_code,user["id"]
    )
    # 首次配牌 201；同一联展单中断重试命中幂等回放时返回 200。
    if replayed:
        response.status_code=200
    return payload


def _get_interchange(order_no:str):
    with transaction() as conn:
        return interchange.get_order(conn,order_no)


def _list_interchange(limit:int):
    with transaction() as conn:
        return interchange.list_orders(conn,limit)


# 联展单主路径（命名与 migrations/030_interchange_loans 对齐）。
@router.post("/interchange-orders",status_code=201)
def create_interchange_order(
    body:InterchangeOrderRequest, response:Response,
    user=Depends(allow("admin","operator"))
):
    return _create_interchange(body,user,response)


@router.get("/interchange-orders/{order_no}")
def get_interchange_order(order_no:str,_=Depends(allow())):
    return _get_interchange(order_no)


@router.get("/interchange-orders")
def list_interchange_orders(
    limit:int=Query(25,ge=1,le=100),_=Depends(allow())
):
    return _list_interchange(limit)


# 等价路径别名，方便按“联展/配牌”语义检索的调用方。
@router.post("/interchange/orders",status_code=201)
def create_interchange_order_alias(
    body:InterchangeOrderRequest, response:Response,
    user=Depends(allow("admin","operator"))
):
    return _create_interchange(body,user,response)


@router.get("/interchange/orders/{order_no}")
def get_interchange_order_alias(order_no:str,_=Depends(allow())):
    return _get_interchange(order_no)


@router.post("/plate-allocations",status_code=201)
def create_plate_allocation(
    body:InterchangeOrderRequest, response:Response,
    user=Depends(allow("admin","operator"))
):
    return _create_interchange(body,user,response)


@router.get("/plate-allocations/{order_no}")
def get_plate_allocation(order_no:str,_=Depends(allow())):
    return _get_interchange(order_no)


# 再一组自然命名别名：联展（joint exhibition）配牌单。
@router.post("/joint-orders",status_code=201)
def create_joint_order(
    body:InterchangeOrderRequest, response:Response,
    user=Depends(allow("admin","operator"))
):
    return _create_interchange(body,user,response)


@router.get("/joint-orders/{order_no}")
def get_joint_order(order_no:str,_=Depends(allow())):
    return _get_interchange(order_no)


@router.get("/joint-orders")
def list_joint_orders(
    limit:int=Query(25,ge=1,le=100),_=Depends(allow())
):
    return _list_interchange(limit)
