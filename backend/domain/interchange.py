"""联展两柜配牌：一次联展单为两柜各领一块合底座的牌。

规则（与任务约定一一对应）：
* 硬约束（肩宽/孔形）先于得分，不兼容的牌不参与排序；
* 特征对整体放大一倍保持不变（见 domain.pair_features），翻制前后分数与配给一致；
* 主柜优先取自己的首选；副柜在剩余牌中取首选，同一物理牌不会被两柜重复占用；
* 整张单在一个事务内完成：两柜都能配齐才写借用，否则一块也不占；
* 以联展单号 order_no 幂等：中断后用同一单号重试，只返回原配牌，不重复记借用。

并发策略：同一单号用事务级咨询锁串行化（幂等回放）；不同单号不加全局锁，
只锁定各自选中的牌行并复查在借状态，撞上并发占用时由 :func:`submit_order`
换新事务重试；数据库的 ``single_plate_out`` 部分唯一索引是最终兜底。
"""

import time

from psycopg.errors import DeadlockDetected, UniqueViolation

from core.db import transaction
from core.errors import DomainError
from domain import collection, pair_features, pair_ranker

# 与 bootstrap(884300)、seed_demo(884301) 区分的联展分配锁类别键。
ORDER_LOCK_KEY = 884302
MIN_HISTORY = 16
MAX_ATTEMPTS = 8

ROLE_MAIN = "main"
ROLE_SECONDARY = "secondary"
ROLES = (ROLE_MAIN, ROLE_SECONDARY)


class _Contention(Exception):
    """Selected plate was taken by a concurrent allocation; retry fresh."""


def _history(conn):
    history = conn.execute(
        "SELECT * FROM plate_comparisons ORDER BY code LIMIT 240"
    ).fetchall()
    if len(history) < MIN_HISTORY:
        raise DomainError(409, "Insufficient known archive comparisons")
    return history


def rank_shelf(conn, box, model):
    """Rank every shelf plate for one cabinet; returns candidate entries.

    Each entry is ``{"plate": row, "score": float|None, "rejection": str|None}``
    ordered exactly like ``plate_candidates`` listing: score DESC NULLS LAST,
    then plate code ASC.
    """
    plates = collection.shelf(conn)
    feasible_rows = []
    entries = []
    for plate in plates:
        rejection = pair_features.constraint(box, plate)
        if rejection is None:
            feasible_rows.append((len(entries), pair_features.placement(box, plate)))
        entries.append({"plate": plate, "score": None, "rejection": rejection})
    scores = pair_ranker.scores(model, [features for _idx, features in feasible_rows])
    for (idx, _features), score in zip(feasible_rows, scores):
        entries[idx]["score"] = score
    entries.sort(
        key=lambda item: (
            item["score"] is None,
            -(item["score"] if item["score"] is not None else 0.0),
            item["plate"]["code"],
        )
    )
    return entries


def _available(entry):
    return entry["rejection"] is None and entry["plate"]["active_loan"] is None


def _candidate_rows(conn, search_id):
    return conn.execute(
        "SELECT * FROM plate_candidates WHERE search_id=%s "
        "ORDER BY score DESC NULLS LAST, plate_code",
        (search_id,),
    ).fetchall()


def _order_payload(conn, order):
    allocations = conn.execute(
        "SELECT a.id, a.cabinet_role, a.model_code, a.search_id, a.plate_code, "
        "a.score, a.rank_position, a.loan_id, p.inscription, p.archive_notch, "
        "l.state AS loan_state, l.checkout_notch AS recorded_notch "
        "FROM interchange_allocations a "
        "JOIN scale_plates p ON p.code=a.plate_code "
        "JOIN plate_loans l ON l.id=a.loan_id "
        "WHERE a.order_id=%s "
        "ORDER BY CASE a.cabinet_role WHEN 'main' THEN 0 ELSE 1 END",
        (order["id"],),
    ).fetchall()
    items = []
    by_role = {}
    for row in allocations:
        item = dict(row)
        item["role"] = row["cabinet_role"]
        item["cabinet"] = row["cabinet_role"]
        item["rank"] = row["rank_position"]
        item["allocation_id"] = row["id"]
        item["candidates"] = _candidate_rows(conn, row["search_id"])
        items.append(item)
        by_role[row["cabinet_role"]] = item
    payload = {
        "id": order["id"],
        "order_id": order["id"],
        "order_no": order["order_no"],
        "state": order["state"],
        "status": order["state"],
        "failure": order["failure"],
        "main_model_code": order["main_model_code"],
        "secondary_model_code": order["secondary_model_code"],
        "requested_by": order["requested_by"],
        "created_at": order["created_at"],
        "updated_at": order["updated_at"],
        "allocations": items,
        "results": items,
        "items": items,
        ROLE_MAIN: by_role.get(ROLE_MAIN),
        ROLE_SECONDARY: by_role.get(ROLE_SECONDARY),
    }
    return payload


def get_order(conn, order_no):
    order = conn.execute(
        "SELECT * FROM interchange_orders WHERE order_no=%s", (order_no,)
    ).fetchone()
    if order is None:
        raise DomainError(404, "Interchange order not found")
    payload = _order_payload(conn, order)
    payload["replayed"] = True
    return payload


def list_orders(conn, limit=25):
    orders = conn.execute(
        "SELECT * FROM interchange_orders ORDER BY id DESC LIMIT %s", (limit,)
    ).fetchall()
    result = []
    for order in orders:
        payload = _order_payload(conn, order)
        payload["replayed"] = False
        result.append(payload)
    return {"orders": result}


def allocate(conn, order_no, main_code, secondary_code, actor):
    """One transaction attempt at the joint allocation.

    Returns ``(payload, replayed)``.  Business-rule failures raise
    :class:`DomainError` (no retry); concurrent plate races raise
    :class:`_Contention` so :func:`submit_order` can retry in a fresh transaction.
    """
    # Same order number (interrupted retry / simultaneous submit) is serialized.
    # The two-key xact advisory lock signature is (integer, integer).
    conn.execute(
        "SELECT pg_advisory_xact_lock(%s::integer, hashtext(%s))",
        (ORDER_LOCK_KEY, order_no),
    )

    existing = conn.execute(
        "SELECT * FROM interchange_orders WHERE order_no=%s", (order_no,)
    ).fetchone()
    if existing is not None:
        payload = _order_payload(conn, existing)
        payload["replayed"] = True
        return payload, True

    if main_code == secondary_code:
        raise DomainError(400, "The two cabinets must be different scale models")
    main_box = collection.model(conn, main_code)
    secondary_box = collection.model(conn, secondary_code)

    history = _history(conn)
    model = pair_ranker.fit(history)

    main_ranking = rank_shelf(conn, main_box, model)
    secondary_ranking = rank_shelf(conn, secondary_box, model)

    main_pick = next((entry for entry in main_ranking if _available(entry)), None)
    if main_pick is None:
        raise DomainError(
            409, f"主柜 {main_code} 没有可领的合底座牌：余牌凑不齐两柜，本单不占用任何牌"
        )
    taken = {main_pick["plate"]["code"]}
    secondary_pick = next(
        (entry for entry in secondary_ranking
         if _available(entry) and entry["plate"]["code"] not in taken),
        None,
    )
    if secondary_pick is None:
        raise DomainError(
            409, f"副柜 {secondary_code} 没有剩余的合底座牌：余牌凑不齐两柜，本单不占用任何牌"
        )

    # Lock the two chosen plate rows in code order and re-check active loans.
    # Concurrent allocations that prefer the same plate serialize here; the
    # partial unique index on active loans is the final correctness guard.
    for code in sorted({main_pick["plate"]["code"], secondary_pick["plate"]["code"]}):
        collection.plate(conn, code, lock=True)
        occupied = conn.execute(
            "SELECT id FROM plate_loans WHERE plate_code=%s AND state='out' LIMIT 1",
            (code,),
        ).fetchone()
        if occupied is not None:
            raise _Contention(code)

    order = conn.execute(
        "INSERT INTO interchange_orders"
        "(order_no,main_model_code,secondary_model_code,requested_by,state) "
        "VALUES (%s,%s,%s,%s,'allocated') RETURNING *",
        (order_no, main_code, secondary_code, actor),
    ).fetchone()

    plan = (
        (ROLE_MAIN, main_box, main_ranking, main_pick),
        (ROLE_SECONDARY, secondary_box, secondary_ranking, secondary_pick),
    )
    for role, box, ranking, pick in plan:
        search = conn.execute(
            "INSERT INTO model_plate_searches(model_code,requested_by) "
            "VALUES (%s,%s) RETURNING id",
            (box["code"], actor),
        ).fetchone()
        search_id = search["id"]
        with conn.cursor() as cur:
            cur.executemany(
                "INSERT INTO plate_candidates(search_id,plate_code,score,rejection) "
                "VALUES (%s,%s,%s,%s)",
                [(search_id, entry["plate"]["code"], entry["score"], entry["rejection"])
                 for entry in ranking],
            )
        conn.execute(
            "UPDATE model_plate_searches SET state='ranked' WHERE id=%s", (search_id,)
        )
        plate = pick["plate"]
        loan = conn.execute(
            "INSERT INTO plate_loans"
            "(search_id,plate_code,checkout_notch,borrower,order_id) "
            "VALUES (%s,%s,%s,%s,%s) RETURNING id",
            (search_id, plate["code"], plate["archive_notch"], actor, order["id"]),
        ).fetchone()
        rank_position = ranking.index(pick) + 1
        conn.execute(
            "INSERT INTO interchange_allocations"
            "(order_id,cabinet_role,model_code,search_id,plate_code,score,"
            "rank_position,loan_id) VALUES (%s,%s,%s,%s,%s,%s,%s,%s)",
            (order["id"], role, box["code"], search_id, plate["code"],
             pick["score"], rank_position, loan["id"]),
        )
        conn.execute(
            "UPDATE model_plate_searches SET state='loaned' WHERE id=%s", (search_id,)
        )

    payload = _order_payload(conn, order)
    payload["replayed"] = False
    return payload, False


def submit_order(order_no, main_code, secondary_code, actor, *, attempts=MAX_ATTEMPTS):
    """Run :func:`allocate` in fresh transactions, retrying concurrency races."""
    for attempt in range(attempts):
        try:
            with transaction() as conn:
                return allocate(conn, order_no, main_code, secondary_code, actor)
        except _Contention:
            # A preferred plate was just taken: re-read the shelf immediately
            # and pick the next available one.
            continue
        except (UniqueViolation, DeadlockDetected):
            # Same-order race resolved by the unique key, or a plate/loan race
            # that slipped past the row lock: re-read the shelf and retry.
            time.sleep(min(0.005 * (attempt + 1), 0.05))
    raise DomainError(409, "配牌并发冲突，请按联展单重试")
