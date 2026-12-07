"""
Модуль инициализации схемы базы данных SQLite (Этап 4).

Создаёт таблицы students, courses и enrollments с включённой проверкой
внешних ключей (PRAGMA foreign_keys = ON) и ограничениями целостности.
"""

from pathlib import Path
import sqlite3


DEFAULT_DB_PATH = Path(__file__).resolve().parent / "edu.db"

SCHEMA_SQL = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS students (
    email TEXT PRIMARY KEY CHECK (instr(email, '@') > 1),
    full_name TEXT NOT NULL CHECK (length(trim(full_name)) > 0),
    phone TEXT,
    registered_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS courses (
    course_code TEXT PRIMARY KEY CHECK (length(trim(course_code)) > 0),
    title TEXT NOT NULL CHECK (length(trim(title)) > 0),
    price REAL NOT NULL CHECK (price >= 0),
    default_format TEXT NOT NULL CHECK (default_format IN ('online', 'offline', 'hybrid'))
);

CREATE TABLE IF NOT EXISTS enrollments (
    enrollment_id TEXT PRIMARY KEY CHECK (length(trim(enrollment_id)) > 0),
    student_email TEXT NOT NULL,
    course_code TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('new', 'pending', 'confirmed', 'paid', 'cancelled')),
    created_at TEXT NOT NULL,
    duration_hours INTEGER NOT NULL CHECK (duration_hours > 0),
    format TEXT NOT NULL CHECK (format IN ('online', 'offline', 'hybrid')),
    FOREIGN KEY (student_email) REFERENCES students(email) ON UPDATE CASCADE ON DELETE RESTRICT,
    FOREIGN KEY (course_code) REFERENCES courses(course_code) ON UPDATE CASCADE ON DELETE RESTRICT
);

CREATE INDEX IF NOT EXISTS idx_enrollments_student ON enrollments(student_email);
CREATE INDEX IF NOT EXISTS idx_enrollments_course ON enrollments(course_code);
CREATE INDEX IF NOT EXISTS idx_enrollments_status ON enrollments(status);
"""


def get_connection(db_path: Path | str = DEFAULT_DB_PATH) -> sqlite3.Connection:
    """Открывает соединение с SQLite и принудительно активирует внешние ключи."""
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_schema(conn: sqlite3.Connection) -> None:
    """Создаёт таблицы и индексы в переданном соединении SQLite."""
    conn.executescript(SCHEMA_SQL)
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.commit()


if __name__ == "__main__":
    with get_connection(DEFAULT_DB_PATH) as connection:
        init_schema(connection)
    print(f"Схема базы данных успешно инициализирована: {DEFAULT_DB_PATH}")
