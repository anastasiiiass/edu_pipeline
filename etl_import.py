"""
Модуль ETL-конвейера CSV -> SQLite (Этап 5).

Реализует разделение фаз Extract -> Transform & Validate -> Load:
- Читает data/final/enrollments_raw.csv без изменения исходного файла.
- Валидирует строки с помощью validators.py и проверяет ссылочную целостность по БД.
- Загружает корректные заявки в edu.db с защитой от дублей.
- Сохраняет отклонённые строки с причинами в rejected_enrollments.csv и сводку в etl_report.txt.
"""

import csv
from pathlib import Path
import sqlite3
from typing import Any

from batch_load import load_reference_data
from create_db import DEFAULT_DB_PATH, get_connection, init_schema
from queries import insert_enrollment_idempotent
from validators import validate_enrollment_record


BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR.parent / "data" / "final"
RAW_CSV_PATH = DATA_DIR / "enrollments_raw.csv"
REJECTED_CSV_PATH = BASE_DIR / "rejected_enrollments.csv"
ETL_REPORT_PATH = BASE_DIR / "etl_report.txt"


def extract_raw_enrollments(filepath: Path) -> list[tuple[int, dict[str, str]]]:
    """Фаза Extract: читает исходный CSV и возвращает пары (номер_строки, словарь)."""
    with filepath.open(mode="r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        return [(idx, dict(row)) for idx, row in enumerate(reader, start=2)]


def _load_db_lookups(conn: sqlite3.Connection) -> tuple[set[str], dict[str, str]]:
    """Загружает из БД множество e-mail студентов и словарь форматов курсов по умолчанию."""
    students = {
        row["email"] for row in conn.execute("SELECT email FROM students;").fetchall()
    }
    courses = {
        row["course_code"]: row["default_format"]
        for row in conn.execute("SELECT course_code, default_format FROM courses;").fetchall()
    }
    return students, courses


def transform_and_validate(
    raw_rows: list[tuple[int, dict[str, str]]],
    valid_students: set[str],
    course_defaults: dict[str, str],
) -> tuple[list[dict[str, Any]], list[dict[str, str]]]:
    """
    Фаза Transform & Validate:
    Проверяет каждую строку по правилам Этапа 3 и справочникам БД.
    Возвращает (валидные_записи, отклонённые_записи_с_причинами).
    """
    valid_records: list[dict[str, Any]] = []
    rejected_records: list[dict[str, str]] = []
    seen_ids_in_batch: set[str] = set()

    for line_no, raw in raw_rows:
        keys = list(raw.keys())
        k_id, k_email, k_course, k_status, k_date, k_hours, k_format = keys[:7]

        is_ok, errors = validate_enrollment_record(raw)
        reasons = list(errors)

        eid = str(raw.get(k_id, "")).strip()
        email = str(raw.get(k_email, "")).strip().lower()
        course_code = str(raw.get(k_course, "")).strip().upper()
        status = str(raw.get(k_status, "")).strip().lower()
        created_at = str(raw.get(k_date, "")).strip().replace("/", "-").replace(".", "-")[:10]
        raw_format = str(raw.get(k_format, "")).strip().lower()

        if email and email not in valid_students:
            reasons.append(f"Студент '{email}' не найден в справочнике students")

        if course_code and course_code not in course_defaults:
            reasons.append(f"Курс '{course_code}' не найден в справочнике courses")

        if eid and eid in seen_ids_in_batch:
            reasons.append(f"Дубликат ID заявки '{eid}' внутри входного файла")

        if not is_ok or reasons:
            rejected_records.append(
                {
                    "line_number": str(line_no),
                    "enrollment_id": eid,
                    "student_email": email,
                    "course_code": course_code,
                    "reason": "; ".join(reasons),
                }
            )
            continue

        seen_ids_in_batch.add(eid)
        resolved_format = raw_format if raw_format else course_defaults[course_code]

        valid_records.append(
            {
                "enrollment_id": eid,
                "student_email": email,
                "course_code": course_code,
                "status": status,
                "created_at": created_at,
                "duration_hours": int(str(raw.get(k_hours, "0")).strip()),
                "format": resolved_format,
            }
        )

    return valid_records, rejected_records


def load_enrollments_to_db(
    conn: sqlite3.Connection, valid_records: list[dict[str, Any]]
) -> tuple[int, int]:
    """
    Фаза Load: идемпотентно загружает валидные заявки в таблицу enrollments.
    Возвращает (количество_вставленных, количество_пропущенных_дублей_в_БД).
    """
    inserted = 0
    already_exists = 0

    with conn:
        for rec in valid_records:
            if insert_enrollment_idempotent(conn, rec):
                inserted += 1
            else:
                already_exists += 1

    return inserted, already_exists


def save_rejected_csv(rejected: list[dict[str, str]], out_path: Path) -> None:
    """Сохраняет отклонённые строки и причины отказа в CSV."""
    fieldnames = ["line_number", "enrollment_id", "student_email", "course_code", "reason"]
    with out_path.open(mode="w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rejected)


def run_etl(db_path: Path = DEFAULT_DB_PATH) -> str:
    """Запускает полный цикл ETL и возвращает текст итогового отчёта."""
    # Гарантируем актуальность схемы и справочников перед загрузкой заявок
    load_reference_data(db_path)

    raw_rows = extract_raw_enrollments(RAW_CSV_PATH)

    with get_connection(db_path) as conn:
        init_schema(conn)
        valid_students, course_defaults = _load_db_lookups(conn)
        valid_records, rejected_records = transform_and_validate(
            raw_rows, valid_students, course_defaults
        )
        inserted_count, db_duplicates_count = load_enrollments_to_db(conn, valid_records)
        total_in_db = conn.execute("SELECT COUNT(*) FROM enrollments;").fetchone()[0]

    save_rejected_csv(rejected_records, REJECTED_CSV_PATH)

    report_lines = [
        "=== ОТЧЁТ О ВЫПОЛНЕНИИ ETL-КОНВЕЙЕРА (Этап 5) ===",
        f"Источник данных: {RAW_CSV_PATH.name}",
        f"Всего прочитано строк (без заголовка): {len(raw_rows)}",
        f"Прошли валидацию: {len(valid_records)}",
        f"Отклонено с ошибками/дублями файла: {len(rejected_records)}",
        f"Новых записей добавлено в БД: {inserted_count}",
        f"Пропущено (уже существовали в БД): {db_duplicates_count}",
        f"Итого заявок в таблице enrollments: {total_in_db}",
        f"Протокол отклонений сохранён в: {REJECTED_CSV_PATH.name}",
    ]
    report_text = "\n".join(report_lines)

    with ETL_REPORT_PATH.open(mode="w", encoding="utf-8") as f:
        f.write(report_text + "\n")

    return report_text


if __name__ == "__main__":
    summary = run_etl()
    print(summary)
