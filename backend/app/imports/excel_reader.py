from io import BytesIO

from openpyxl import load_workbook

from app.core.errors import AppError


def read_xlsx(content: bytes, required_headers: list[str]) -> list[tuple[int, dict[str, object]]]:
    if not content:
        raise AppError("EMPTY_FILE", "上传文件为空", 400)
    if not content.startswith(b"PK"):
        raise AppError("INVALID_XLSX", "文件内容不是有效的 xlsx", 400)
    try:
        workbook = load_workbook(BytesIO(content), read_only=True, data_only=False)
    except Exception as exc:
        raise AppError("INVALID_XLSX", "无法解析 xlsx 文件", 400) from exc
    if len(workbook.sheetnames) != 1:
        raise AppError("INVALID_WORKBOOK", "导入文件必须且只能包含一个工作表", 422)
    sheet = workbook.active
    rows = sheet.iter_rows()
    try:
        header_cells = next(rows)
    except StopIteration as exc:
        raise AppError("EMPTY_FILE", "工作表为空", 400) from exc
    headers = [str(cell.value).strip() if cell.value is not None else "" for cell in header_cells]
    missing = [header for header in required_headers if header not in headers]
    if missing:
        raise AppError(
            "MISSING_COLUMNS",
            "缺少必填列",
            422,
            [{"field": column, "message": "缺少必填列"} for column in missing],
        )
    if sheet.max_row > 2001 or sheet.max_column > 30:
        raise AppError("FILE_TOO_LARGE", "导入文件行数或列数超过限制", 422)
    result: list[tuple[int, dict[str, object]]] = []
    for row_number, cells in enumerate(rows, start=2):
        if all(cell.value is None for cell in cells):
            continue
        values: dict[str, object] = {}
        for index, cell in enumerate(cells):
            if index >= len(headers) or not headers[index]:
                continue
            if cell.data_type == "f":
                raise AppError(
                    "FORMULA_NOT_ALLOWED",
                    f"第 {row_number} 行包含不允许的公式",
                    422,
                    [{"row": row_number, "field": headers[index], "message": "公式单元格不允许"}],
                )
            value = cell.value
            if isinstance(value, str) and len(value) > 2000:
                raise AppError("CELL_TOO_LONG", f"第 {row_number} 行存在超长内容", 422)
            values[headers[index]] = value
        result.append((row_number, values))
    if not result:
        raise AppError("EMPTY_FILE", "文件没有可导入数据", 400)
    return result

