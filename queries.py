"""
Модуль параметризованных SQL-запросов DB-API 2.0 (Этап 4).

Все пользовательские данные передаются исключительно через плейсхолдеры (?, :name),
что полностью исключает SQL-инъекции.
"""

import sqlite3
from typing import Any


UPSERT_STUDENT_SQL = """
INSERT INTO students (email, full_name, phone, registered_at)
VALUES (:email, :full_name, :phone, :registered_at)
ON CONFLICT(email) DO UPDATE SET
    full_name = excluded.full_name,
    phone = excluded.phone,
    registered_at = excluded.registered_at;
"""

UPSERT_COURSE_SQL = """
INSERT INTO courses (course_code, title, price, default_format)
VALUES (:course_code, :title, :price, :default_format)
ON CONFLICT(course_code) DO UPDATE SET
    title = excluded.title,
    price = excluded.price,
    default_format = excluded.default_format;
"""

INSERT_ENROLLMENT_IGNORE_SQL = """
INSERT OR IGNORE INTO enrollments (
    enrollment_id, student_email, course_code, status, created_at, duration_hours, format
)
VALUES (
    :enrollment_id, :student_email, :course_code, :status, :created_at, :duration_hours, :format
);
"""

INSERT_ENROLLMENT_STRICT_SQL = """
INSERT INTO enrollments (
    enrollment_id, student_email, course_code, status, created_at, duration_hours, format
)
VALUES (
    :enrollment_id, :student_email, :course_code, :status, :created_at, :duration_hours, :format
);
"""


def upsert_students(conn: sqlite3.Connection, students: list[dict[str, Any]]) -> int:
    """Пакетно добавляет или обновляет записи справочника студентов."""
    cursor = conn.executemany(UPSERT_STUDENT_SQL, students)
    return cursor.rowcount


def upsert_courses(conn: sqlite3.Connection, courses: list[dict[str, Any]]) -> int:
    """Пакетно добавляет или обновляет записи справочника курсов."""
    cursor = conn.executemany(UPSERT_COURSE_SQL, courses)
    return cursor.rowcount


def insert_enrollment_idempotent(
    conn: sqlite3.Connection, record: dict[str, Any]
) -> bool:
    """
    Вставляет заявку с защитой от дублей (INSERT OR IGNORE).
    Возвращает True, если строка была добавлена, и False, если такой ID уже есть.
    """
    cursor = conn.execute(INSERT_ENROLLMENT_IGNORE_SQL, record)
    return cursor.rowcount == 1


def fetch_course_summary(conn: sqlite3.Connection) -> list[dict[str, Any]]:
    """Возвращает агрегированную статистику по курсам для выгрузки во внешние системы."""
    sql = """
    SELECT
        c.course_code,
        c.title,
        c.price,
        COUNT(e.enrollment_id) AS enrollments_count,
        COALESCE(SUM(e.duration_hours), 0) AS total_hours,
        ROUND(COUNT(e.enrollment_id) * c.price, 2) AS estimated_revenue
    FROM courses c
    LEFT JOIN enrollments e ON e.course_code = c.course_code
    GROUP BY c.course_code, c.title, c.price
    ORDER BY enrollments_count DESC, c.course_code ASC;
    """
    rows = conn.execute(sql).fetchall()
    return [dict(row) for row in rows]


def fetch_enrollments_by_status(
    conn: sqlite3.Connection, status: str
) -> list[dict[str, Any]]:
    """Возвращает список заявок с заданным статусом через параметризованный фильтр."""
    sql = """
    SELECT
        e.enrollment_id,
        e.student_email,
        s.full_name AS student_name,
        e.course_code,
        c.title AS course_title,
        e.status,
        e.created_at,
        e.duration_hours,
        e.format
    FROM enrollments e
    JOIN students s ON s.email = e.student_email
    JOIN courses c ON c.course_code = e.course_code
    WHERE e.status = ?
    ORDER BY e.created_at ASC, e.enrollment_id ASC;
    """
    rows = conn.execute(sql, (status.strip().lower(),)).fetchall()
    return [dict(row) for row in rows]
