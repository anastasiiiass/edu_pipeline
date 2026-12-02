"""Замеры timeit: сравнение вариантов кода. Результат записывается в results"""

import importlib.util
import sys
import timeit
from collections import deque
from pathlib import Path

import fixed_report
from review_queue import pipeline_deque, pipeline_functional

RESULTS = Path(__file__).with_name("results")
BUGGY_FILE = Path(__file__).with_name("data") / "buggy_report.py"
REPEAT, NUMBER = 5, 10

STATUSES = ["new", "on_review", "enrolled", "completed", "cancelled"]
ENROLLMENTS = [
    {"enrollment_id": f"EDU-202609-{i:05d}", "student_email": "a@b.ru", "course_code": "PY-100",
     "status": STATUSES[i % 5], "created_date": f"2026-09-{i % 28 + 1:02d}"}
    for i in range(20_000)
]
TUPLES = [(f"EDU-{i}", STATUSES[i % 5], 36.0) for i in range(50_000)]


def load_buggy():
    """Подключает buggy_report.py без изменения файла (кэш .pyc не создаётся)."""

    sys.dont_write_bytecode = True
    spec = importlib.util.spec_from_file_location("buggy_report", BUGGY_FILE)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def drain_list(size: int) -> None:
    """Опустошает список через pop(0)."""

    items = list(range(size))
    while items:
        items.pop(0)


def drain_deque(size: int) -> None:
    """Опустошает deque через popleft()."""

    items = deque(range(size))
    while items:
        items.popleft()


def verdict(faster: tuple, slower: tuple) -> str:
    """Формулирует вывод; близкие результаты считаются погрешностью."""

    ratio = slower[0] / faster[0]
    if ratio < 1.15:
        return "  Вывод: разница в пределах погрешности"
    return f"  Вывод: быстрее {faster[1]} (в {ratio:.1f} раза)"


def measure(func) -> float:
    """Лучшее время одного вызова в миллисекундах (минимум из REPEAT серий)."""

    return min(timeit.repeat(func, number=NUMBER, repeat=REPEAT)) / NUMBER * 1000


def main() -> None:
    """Выполняет три сравнения и записывает протокол."""

    buggy = load_buggy()
    pairs = [
        ("Очередь заявок, 20 000 строк", "list comprehension", lambda: pipeline_deque(ENROLLMENTS),
         "filter/map/lambda", lambda: pipeline_functional(ENROLLMENTS)),
        ("Опустошение очереди, 20 000 элементов", "list.pop(0)", lambda: drain_list(20_000),
         "deque.popleft()", lambda: drain_deque(20_000)),
        ("Поиск по статусу, 50 000 строк", "buggy (sort + фильтр)", lambda: buggy.find_by_status(list(TUPLES), "new"),
         "fixed (только фильтр)", lambda: fixed_report.find_by_status(TUPLES, "new")),
    ]
    lines = [f"Замеры timeit: {REPEAT} серий по {NUMBER} вызовов, берётся лучшая серия.", ""]
    for title, name_a, func_a, name_b, func_b in pairs:
        time_a, time_b = measure(func_a), measure(func_b)
        faster, slower = sorted([(time_a, name_a), (time_b, name_b)])
        lines += [title,
                  f"  {name_a}: {time_a:.2f} мс",
                  f"  {name_b}: {time_b:.2f} мс",
                  verdict(faster, slower), ""]
    RESULTS.mkdir(exist_ok=True)
    text = "\n".join(lines)
    (RESULTS / "performance.txt").write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
    