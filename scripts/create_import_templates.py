from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "templates"

TEMPLATES = {
    "users-import-template.xlsx": [
        "role",
        "username",
        "initial_password",
        "identifier",
        "name",
        "department_or_major",
        "cohort_year",
        "class_name",
        "title",
    ],
    "timetable-import-template.xlsx": [
        "class_code",
        "academic_year",
        "semester",
        "weekday",
        "start_period",
        "end_period",
        "week_start",
        "week_end",
        "week_pattern",
        "location",
    ],
}


def build() -> None:
    OUTPUT.mkdir(exist_ok=True)
    for filename, headers in TEMPLATES.items():
        workbook = Workbook()
        sheet = workbook.active
        sheet.title = "import"
        sheet.append(headers)
        for cell in sheet[1]:
            cell.font = Font(bold=True, color="FFFFFF")
            cell.fill = PatternFill("solid", fgColor="0B8B88")
        sheet.freeze_panes = "A2"
        for column in sheet.columns:
            sheet.column_dimensions[column[0].column_letter].width = max(
                14,
                len(str(column[0].value)) + 3,
            )
        workbook.save(OUTPUT / filename)


if __name__ == "__main__":
    build()
