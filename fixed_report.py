"""
Исправленный модуль генерации сводного отчёта (Этап 7).

Заменяет дефектный data/final/buggy_report.py (исходный файл не изменён).
Устранённые дефекты:
- DEF-01: Мутация входного списка словарей при нормализации полей.
- DEF-02: ZeroDivisionError при расчёте средней длительности на пустом списке.
- DEF-03: KeyError / TypeError при пропуске необязательных ключей или некорректных числах.
- DEF-04: Оптимизация группировки с O(N^2) до O(N) через dict/defaultdict.
"""

from collections import defaultdict
from typing import Any


def build_summary_report(records: list[dict[str, Any]]) -> dict[str, Any]:
    """
    Формирует сводный отчёт по списку заявок без мутации исходных данных.
    Корректно обрабатывает пустые выборки и неполные записи.
    """
    if not records:
        return {
            "total_records": 0,
            "avg_duration": 0.0,
            "by_course": {},
            "by_status": {},
        }

    by_course_acc: defaultdict[str, dict[str, Any]] = defaultdict(
        lambda: {"count": 0, "total_hours": 0}
    )
    by_status_acc: defaultdict[str, int] = defaultdict(int)

    valid_durations: list[int] = []

    for item in records:
        # Не мутируем исходный словарь item!
        course = str(item.get("course_code") or "UNKNOWN").strip().upper()
        status = str(item.get("status") or "unknown").strip().lower()

        raw_hours = item.get("duration_hours", 0)
        try:
            hours = int(raw_hours) if raw_hours is not None else 0
        except (ValueError, TypeError):
            hours = 0

        if hours > 0:
            valid_durations.append(hours)

        by_course_acc[course]["count"] += 1
        by_course_acc[course]["total_hours"] += max(hours, 0)
        by_status_acc[status] += 1

    avg_duration = (
        round(sum(valid_durations) / len(valid_durations), 2)
        if valid_durations
        else 0.0
    )

    return {
        "total_records": len(records),
        "avg_duration": avg_duration,
        "by_course": dict(by_course_acc),
        "by_status": dict(by_status_acc),
    }
