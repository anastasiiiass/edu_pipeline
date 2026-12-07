"""
Модуль формирования очереди проверки заявок (Этап 2).

Реализует два эквивалентных конвейера (pipeline) обработки сырых заявок
без мутации исходных данных:
1. Функциональный конвейер на базе filter / map / lambda.
2. Конвейер на базе list comprehension.

Использует структуры данных из модуля collections: Counter, defaultdict, deque.
"""

from collections import Counter, defaultdict, deque
import csv
from pathlib import Path
from typing import Any


DATA_DIR = Path(__file__).resolve().parent.parent / "data" / "final"


def load_csv_records(filepath: Path) -> list[dict[str, str]]:
    """Загружает записи из CSV-файла в список словарей с явной кодировкой UTF-8."""
    with filepath.open(mode="r", encoding="utf-8", newline="") as file:
        return [dict(row) for row in csv.DictReader(file)]


def _extract_lookup_sets(
    students: list[dict[str, str]], courses: list[dict[str, str]]
) -> tuple[set[str], dict[str, dict[str, str]]]:
    """Извлекает множество валидных e-mail студентов и словарь курсов по коду."""
    valid_emails = {
        next(iter(s.values())).strip().lower()
        for s in students
        if s and next(iter(s.values())).strip()
    }
    courses_map = {
        next(iter(c.values())).strip().upper(): c
        for c in courses
        if c and next(iter(c.values())).strip()
    }
    return valid_emails, courses_map


def _normalize_row(
    row: dict[str, str], courses_map: dict[str, dict[str, str]]
) -> dict[str, Any]:
    """Возвращает новый нормализованный словарь заявки без изменения исходного."""
    keys = list(row.keys())
    k_id, k_email, k_course, k_status, k_date, k_hours, k_format = keys[:7]

    course_code = row[k_course].strip().upper()
    default_fmt = ""
    if course_code in courses_map:
        c_vals = list(courses_map[course_code].values())
        default_fmt = c_vals[3].strip() if len(c_vals) > 3 else ""

    raw_fmt = row[k_format].strip()
    resolved_format = raw_fmt if raw_fmt else (default_fmt or "online")

    try:
        hours_val = int(float(row[k_hours].strip()))
    except (ValueError, AttributeError):
        hours_val = -1

    return {
        "enrollment_id": row[k_id].strip(),
        "student_email": row[k_email].strip().lower(),
        "course_code": course_code,
        "status": row[k_status].strip().lower(),
        "created_at": row[k_date].strip(),
        "duration_hours": hours_val,
        "format": resolved_format.lower(),
    }


def _is_valid_enrollment(
    item: dict[str, Any],
    valid_emails: set[str],
    courses_map: dict[str, dict[str, str]],
) -> bool:
    """Проверяет базовую корректность нормализованной заявки по справочникам."""
    return (
        bool(item["enrollment_id"])
        and item["student_email"] in valid_emails
        and item["course_code"] in courses_map
        and item["duration_hours"] > 0
        and item["status"] in {"new", "pending", "confirmed", "paid", "cancelled"}
    )


def _build_collections_artifacts(
    clean_items: list[dict[str, Any]],
) -> dict[str, Any]:
    """
    Формирует очередь проверки (deque), группировку по курсам (defaultdict)
    и сводную статистику (Counter) по списку валидных заявок.
    """
    # Дедупликация с сохранением порядка поступления
    seen_ids: set[str] = set()
    unique_items: list[dict[str, Any]] = []
    duplicates_count = 0

    for item in clean_items:
        eid = item["enrollment_id"]
        if eid in seen_ids:
            duplicates_count += 1
            continue
        seen_ids.add(eid)
        unique_items.append(item)

    # 1. deque: приоритетные заявки ('new', 'pending') ставим в начало очереди
    review_deque: deque[dict[str, Any]] = deque()
    for item in unique_items:
        if item["status"] in {"new", "pending"}:
            review_deque.appendleft(item)
        else:
            review_deque.append(item)

    # 2. defaultdict: группировка заявок по коду курса
    by_course: defaultdict[str, list[dict[str, Any]]] = defaultdict(list)
    for item in unique_items:
        by_course[item["course_code"]].append(item)

    # 3. Counter: подсчёт распределения по статусам и курсам
    status_counter = Counter(item["status"] for item in unique_items)
    course_counter = Counter(item["course_code"] for item in unique_items)

    return {
        "queue": review_deque,
        "grouped_by_course": dict(by_course),
        "status_counts": status_counter,
        "course_counts": course_counter,
        "duplicates_skipped": duplicates_count,
    }


def pipeline_functional(
    raw_enrollments: list[dict[str, str]],
    students: list[dict[str, str]],
    courses: list[dict[str, str]],
) -> dict[str, Any]:
    """
    Реализация №1: функциональный конвейер на базе map / filter / lambda.
    Не мутирует входные коллекции.
    """
    valid_emails, courses_map = _extract_lookup_sets(students, courses)

    normalized_iter = map(
        lambda r: _normalize_row(r, courses_map),
        raw_enrollments,
    )
    filtered_iter = filter(
        lambda item: _is_valid_enrollment(item, valid_emails, courses_map),
        normalized_iter,
    )
    clean_items = list(filtered_iter)
    return _build_collections_artifacts(clean_items)


def pipeline_comprehension(
    raw_enrollments: list[dict[str, str]],
    students: list[dict[str, str]],
    courses: list[dict[str, str]],
) -> dict[str, Any]:
    """
    Реализация №2: декларативный конвейер на базе list comprehension.
    Не мутирует входные коллекции.
    """
    valid_emails, courses_map = _extract_lookup_sets(students, courses)

    normalized_items = [
        _normalize_row(row, courses_map) for row in raw_enrollments
    ]
    clean_items = [
        item
        for item in normalized_items
        if _is_valid_enrollment(item, valid_emails, courses_map)
    ]
    return _build_collections_artifacts(clean_items)


def verify_equivalence(
    raw_enrollments: list[dict[str, str]],
    students: list[dict[str, str]],
    courses: list[dict[str, str]],
) -> bool:
    """
    Проверяет полную эквивалентность результатов обоих конвейеров
    и гарантирует отсутствие мутации исходных данных.
    """
    snapshot_before = [dict(row) for row in raw_enrollments]

    res_func = pipeline_functional(raw_enrollments, students, courses)
    res_comp = pipeline_comprehension(raw_enrollments, students, courses)

    # Проверка неизменности входных данных
    assert raw_enrollments == snapshot_before, "Ошибка: исходный список был мутирован!"

    # Проверка идентичности всех выходных структур
    assert list(res_func["queue"]) == list(res_comp["queue"]), "Очереди deque не совпадают!"
    assert res_func["grouped_by_course"] == res_comp["grouped_by_course"], "Группировка defaultdict не совпадает!"
    assert res_func["status_counts"] == res_comp["status_counts"], "Счётчики статусов Counter не совпадают!"
    assert res_func["course_counts"] == res_comp["course_counts"], "Счётчики курсов Counter не совпадают!"
    assert res_func["duplicates_skipped"] == res_comp["duplicates_skipped"], "Число дублей не совпадает!"

    return True


if __name__ == "__main__":
    raw_data = load_csv_records(DATA_DIR / "enrollments_raw.csv")
    students_data = load_csv_records(DATA_DIR / "students.csv")
    courses_data = load_csv_records(DATA_DIR / "courses.csv")

    is_equal = verify_equivalence(raw_data, students_data, courses_data)
    result = pipeline_comprehension(raw_data, students_data, courses_data)

    print(f"Эквивалентность конвейеров подтверждена: {is_equal}")
    print(f"Всего в очереди на проверку (deque): {len(result['queue'])} заявок")
    print(f"Отброшено дубликатов: {result['duplicates_skipped']}")
    print(f"Распределение по статусам (Counter): {dict(result['status_counts'])}")
    print(f"Распределение по курсам (Counter): {dict(result['course_counts'])}")
    if result["queue"]:
        print(f"Первая заявка в очереди (приоритетная): {result['queue'][0]}")
