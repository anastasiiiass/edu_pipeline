"""
Модуль экспорта агрегатов в JSON/XML и безопасной проверки внешних ответов (Этап 5).

1. Выгружает сводку по курсам из edu.db в report.json и report.xml.
2. Проверяет внешний ответ (data/final/api_response_error.html) до вызова json.loads(),
   корректно распознавая HTML-страницу ошибки вместо JSON.
"""

from datetime import datetime, timezone
import json
from pathlib import Path
from typing import Any
import xml.etree.ElementTree as ET

from create_db import DEFAULT_DB_PATH, get_connection
from queries import fetch_course_summary


BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR.parent / "data" / "final"
API_ERROR_HTML = DATA_DIR / "api_response_error.html"
REPORT_JSON_PATH = BASE_DIR / "report.json"
REPORT_XML_PATH = BASE_DIR / "report.xml"


def export_to_json(summary_rows: list[dict[str, Any]], out_path: Path = REPORT_JSON_PATH) -> None:
    """Формирует и сохраняет структурированный JSON-отчёт в кодировке UTF-8."""
    payload = {
        "platform": "НОРД-Класс",
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "total_courses": len(summary_rows),
        "total_enrollments": sum(row["enrollments_count"] for row in summary_rows),
        "total_revenue": round(sum(row["estimated_revenue"] for row in summary_rows), 2),
        "courses": summary_rows,
    }
    with out_path.open(mode="w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)


def export_to_xml(summary_rows: list[dict[str, Any]], out_path: Path = REPORT_XML_PATH) -> None:
    """Формирует и сохраняет валидный XML-отчёт в кодировке UTF-8."""
    root = ET.Element(
        "nord_class_report",
        attrib={
            "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "total_courses": str(len(summary_rows)),
        },
    )

    courses_el = ET.SubElement(root, "courses")
    for row in summary_rows:
        course_el = ET.SubElement(courses_el, "course", attrib={"code": str(row["course_code"])})
        ET.SubElement(course_el, "title").text = str(row["title"])
        ET.SubElement(course_el, "price").text = f"{row['price']:.2f}"
        ET.SubElement(course_el, "enrollments_count").text = str(row["enrollments_count"])
        ET.SubElement(course_el, "total_hours").text = str(row["total_hours"])
        ET.SubElement(course_el, "estimated_revenue").text = f"{row['estimated_revenue']:.2f}"

    ET.indent(root, space="  ")
    tree = ET.ElementTree(root)
    tree.write(out_path, encoding="utf-8", xml_declaration=True)


def parse_external_api_response(
    raw_body: str, content_type: str = "application/json"
) -> tuple[bool, Any, str]:
    """
    Безопасно проверяет ответ внешнего API ДО вызова json.loads().
    Защищает интеграцию от падения при получении HTML-заглушки (502/504/404) или пустого ответа.
    """
    stripped = raw_body.strip()
    if not stripped:
        return False, None, "Отклонено до json.loads: пустое тело ответа"

    ct_lower = content_type.lower()
    if "json" not in ct_lower:
        return False, None, f"Отклонено до json.loads: неожиданный Content-Type '{content_type}'"

    lower_head = stripped[:64].lower()
    if lower_head.startswith("<!doctype html") or lower_head.startswith("<html") or stripped.startswith("<"):
        return False, None, "Отклонено до json.loads: получен HTML/XML вместо JSON-объекта"

    if not (stripped.startswith("{") or stripped.startswith("[")):
        return False, None, "Отклонено до json.loads: первый символ ответа не является '{' или '['"

    try:
        parsed = json.loads(stripped)
        return True, parsed, "OK: валидный JSON успешно разобран"
    except json.JSONDecodeError as exc:
        return False, None, f"Ошибка синтаксиса JSON: {exc}"


if __name__ == "__main__":
    with get_connection(DEFAULT_DB_PATH) as conn:
        summary = fetch_course_summary(conn)

    export_to_json(summary, REPORT_JSON_PATH)
    export_to_xml(summary, REPORT_XML_PATH)

    print(f"JSON-выгрузка сохранена: {REPORT_JSON_PATH}")
    print(f"XML-выгрузка сохранена:  {REPORT_XML_PATH}")

    # Проверка безопасного разбора файла ошибки внешнего API
    if API_ERROR_HTML.exists():
        html_content = API_ERROR_HTML.read_text(encoding="utf-8")
        ok, data, message = parse_external_api_response(html_content, content_type="application/json")
        print(f"Проверка {API_ERROR_HTML.name}: success={ok} | {message}")
