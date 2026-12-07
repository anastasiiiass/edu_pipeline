"""
Модуль пакетной загрузки справочников и доказательства атомарности транзакций (Этап 4).

1. Загружает data/final/students.csv и data/final/courses.csv в edu_pipeline/edu.db.
2. Выполняет тест атомарности пакетной загрузки в :memory: БД (успешный commit
   и полный rollback при ошибке в середине пакета).
3. Сохраняет текстовый отчёт в edu_pipeline/transaction_protocol.txt.
"""

import csv
from pathlib import Path
import sqlite3
from typing import Any

from create_db import DEFAULT_DB_PATH, get_connection, init_schema
from queries import INSERT_ENROLLMENT_STRICT_SQL, upsert_courses, upsert_students


BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR.parent / "data" / "final"
PROTOCOL_PATH = BASE_DIR / "transaction_protocol.txt"


def load_students_csv(filepath: Path) -> list[dict[str, Any]]:
    """Читает справочник студентов из CSV в нормализованном виде."""
    records: list[dict[str, Any]] = []
    with filepath.open(mode="r", encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            vals = list(row.values())
            if len(vals) < 4 or not vals[0].strip():
                continue
            records.append(
                {
                    "email": vals[0].strip().lower(),
                    "full_name": vals[1].strip(),
                    "phone": vals[2].strip(),
                    "registered_at": vals[3].strip(),
                }
            )
    return records


def load_courses_csv(filepath: Path) -> list[dict[str, Any]]:
    """Читает справочник курсов из CSV в нормализованном виде."""
    records: list[dict[str, Any]] = []
    with filepath.open(mode="r", encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            vals = list(row.values())
            if len(vals) < 4 or not vals[0].strip():
                continue
            raw_fmt = vals[3].strip().lower()
            fmt = raw_fmt if raw_fmt in {"online", "offline", "hybrid"} else "online"
            records.append(
                {
                    "course_code": vals[0].strip().upper(),
                    "title": vals[1].strip(),
                    "price": float(vals[2].strip()),
                    "default_format": fmt,
                }
            )
    return records


def load_reference_data(db_path: Path = DEFAULT_DB_PATH) -> tuple[int, int]:
    """Загружает справочники студентов и курсов в основную БД в рамках транзакции."""
    students = load_students_csv(DATA_DIR / "students.csv")
    courses = load_courses_csv(DATA_DIR / "courses.csv")

    with get_connection(db_path) as conn:
        init_schema(conn)
        with conn:
            upsert_students(conn, students)
            upsert_courses(conn, courses)

    return len(students), len(courses)


def execute_atomic_batch(
    conn: sqlite3.Connection, batch: list[dict[str, Any]]
) -> tuple[bool, str]:
    """
    Пытается записать пакет заявок в одной транзакции.
    При любой ошибке (IntegrityError / ValueError) откатывает весь пакет целиком.
    """
    try:
        conn.execute("BEGIN;")
        for item in batch:
            conn.execute(INSERT_ENROLLMENT_STRICT_SQL, item)
        conn.commit()
        return True, f"COMMIT: успешно загружено {len(batch)} записей."
    except sqlite3.Error as exc:
        conn.rollback()
        return False, f"ROLLBACK: пакет отклонён из-за ошибки БД ({exc})."


def prove_transaction_atomicity() -> str:
    """
    Демонстрирует и программно проверяет атомарность commit и rollback
    на изолированной базе данных SQLite :memory:.
    """
    log_lines: list[str] = [
        "=== ПРОТОКОЛ ПРОВЕРКИ АТОМАРНОСТИ ТРАНЗАКЦИЙ (SQLite :memory:) ==="
    ]

    conn = get_connection(":memory:")
    init_schema(conn)

    # Подготовка эталонных справочников в :memory:
    with conn:
        upsert_students(
            conn,
            [
                {
                    "email": "ivan@example.com",
                    "full_name": "Иванов Иван",
                    "phone": "+79001112233",
                    "registered_at": "2025-01-10",
                }
            ],
        )
        upsert_courses(
            conn,
            [
                {
                    "course_code": "PY-101",
                    "title": "Python базовый",
                    "price": 15000.0,
                    "default_format": "online",
                }
            ],
        )

    # Сценарий 1: Валидный пакет из 2 заявок -> ожидается COMMIT
    valid_batch = [
        {
            "enrollment_id": "ENR-9001",
            "student_email": "ivan@example.com",
            "course_code": "PY-101",
            "status": "new",
            "created_at": "2025-05-01",
            "duration_hours": 40,
            "format": "online",
        },
        {
            "enrollment_id": "ENR-9002",
            "student_email": "ivan@example.com",
            "course_code": "PY-101",
            "status": "confirmed",
            "created_at": "2025-05-02",
            "duration_hours": 40,
            "format": "online",
        },
    ]

    ok1, msg1 = execute_atomic_batch(conn, valid_batch)
    count_after_commit = conn.execute("SELECT COUNT(*) FROM enrollments;").fetchone()[0]
    assert ok1 and count_after_commit == 2, "Ошибка: валидный пакет не зафиксирован!"
    log_lines.append(f"[Шаг 1 - Успешный пакет] {msg1}")
    log_lines.append(f"  -> Записей в таблице enrollments после COMMIT: {count_after_commit}")

    # Сценарий 2: Пакет из 2 заявок, где 1-я валидна, а 2-я нарушает FOREIGN KEY
    # Ожидается полный ROLLBACK — 1-я заявка (ENR-9003) НЕ должна попасть в БД
    broken_batch = [
        {
            "enrollment_id": "ENR-9003",
            "student_email": "ivan@example.com",
            "course_code": "PY-101",
            "status": "new",
            "created_at": "2025-05-03",
            "duration_hours": 20,
            "format": "online",
        },
        {
            "enrollment_id": "ENR-9004",
            "student_email": "unknown_student@example.com",  # Несуществующий FK!
            "course_code": "PY-101",
            "status": "new",
            "created_at": "2025-05-03",
            "duration_hours": 20,
            "format": "online",
        },
    ]

    ok2, msg2 = execute_atomic_batch(conn, broken_batch)
    count_after_rollback = conn.execute("SELECT COUNT(*) FROM enrollments;").fetchone()[0]
    partial_exists = conn.execute(
        "SELECT COUNT(*) FROM enrollments WHERE enrollment_id = ?;", ("ENR-9003",)
    ).fetchone()[0]

    assert not ok2, "Ошибка: ошибочный пакет должен был вызвать исключение!"
    assert count_after_rollback == 2, "Ошибка: количество записей изменилось после rollback!"
    assert partial_exists == 0, "Ошибка: обнаружена частичная запись ENR-9003 после rollback!"

    log_lines.append(f"[Шаг 2 - Дефектный пакет] {msg2}")
    log_lines.append(f"  -> Записей в таблице enrollments после ROLLBACK: {count_after_rollback}")
    log_lines.append(f"  -> Наличие частичной записи ENR-9003 в БД: {partial_exists} (атомарность доказана)")

    conn.close()
    return "\n".join(log_lines)


if __name__ == "__main__":
    s_count, c_count = load_reference_data(DEFAULT_DB_PATH)
    protocol_text = prove_transaction_atomicity()

    with PROTOCOL_PATH.open(mode="w", encoding="utf-8") as f:
        f.write(protocol_text + "\n")

    print(f"В {DEFAULT_DB_PATH.name} загружено студентов: {s_count}, курсов: {c_count}")
    print(protocol_text)
    print(f"Протокол сохранён в: {PROTOCOL_PATH}")
