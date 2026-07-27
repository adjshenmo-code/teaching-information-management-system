from typing import Any


def ok(data: Any, request_id: str = "") -> dict[str, Any]:
    return {"data": data, "request_id": request_id}


def page(data: list[Any], total: int, page_number: int, page_size: int, request_id: str = ""):
    return {
        "data": data,
        "meta": {"page": page_number, "page_size": page_size, "total": total},
        "request_id": request_id,
    }

