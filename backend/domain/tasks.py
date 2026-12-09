from core.errors import DomainError
from domain.rankings import evaluate


def run(conn,kind,payload):
    if kind!="archive-plate-ranking":
        raise DomainError(400,"Unsupported archive ranking task")
    return evaluate(conn,payload["search_id"])
