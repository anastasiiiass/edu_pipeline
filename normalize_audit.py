"""
Модуль нормализации журнала действий операторов (Этап 3).

Читает data/final/audit_messy.log, применяет упорядоченный конвейер регулярных выражений,
формирует артефакты:
- edu_pipeline/before_after.csv
- edu_pipeline/expected_actual_audit.md
"""

import csv
from pathlib import Path
import re


BASE_DIR = Path(__file__).resolve().parent
DATA_FILE = BASE_DIR.parent / "data" / "final" / "audit_messy.log"
BEFORE_AFTER_CSV = BASE_DIR / "before_after.csv"
EXPECTED_ACTUAL_MD = BASE_DIR / "expected_actual_audit.md"


# Правило 1: Замена табуляций и множественных пробелов на один пробел
MULTI_SPACE_RE = re.compile(r"[ \t]+")

# Правило 2: Схлопывание повторяющихся запятых и пробелов вокруг разделителя полей
DOUBLE_COMMA_RE = re.compile(r"\s*,+\s*")

# Правило 3: Унификация парных кавычек (одинарные/типографские -> стандартные двойные)
# Использует именованную группу и обратную ссылку (?P=q) для сохранения парности
UNIFY_QUOTES_RE = re.compile(r"(?P<q>['«»])(?P<inner>[^'«»\"]*?)(?P=q)")

# Правило 4: Нормализация разделителей даты через обратную ссылку (?P=sep) к формату YYYY-MM-DD
DATE_SEP_RE = re.compile(
    r"\b(?P<y>20\d{2})(?P<sep>[/.])(?P<m>0[1-9]|1[0-2])(?P=sep)(?P<d>0[1-9]|[12]\d|3[01])\b"
)


def normalize_log_line(raw_line: str) -> str:
    """
    Пошагово нормализует строку журнала действий операторов.

    Обоснование порядка правил:
    1. Удаление крайних пробелов и переносов строк (strip) — очистка границ.
    2. Схлопывание табуляций и серий пробелов (MULTI_SPACE_RE) — устранение шума до разбора разделителей.
    3. Схлопывание двойных запятых и пробелов вокруг них (DOUBLE_COMMA_RE) — восстановление структуры CSV/лога.
    4. Унификация кавычек через обратную ссылку (UNIFY_QUOTES_RE) — приведение строковых литералов к единому виду.
    5. Стандартизация дат к ISO-формату YYYY-MM-DD (DATE_SEP_RE) — унификация временных меток.
    """
    step1 = raw_line.strip()
    if not step1:
        return ""

    step2 = MULTI_SPACE_RE.sub(" ", step1)
    step3 = DOUBLE_COMMA_RE.sub(",", step2)
    step4 = UNIFY_QUOTES_RE.sub(r'"\g<inner>"', step3)
    step5 = DATE_SEP_RE.sub(r"\g<y>-\g<m>-\g<d>", step4)
    return step5


def process_audit_log(
    input_path: Path = DATA_FILE,
    csv_out_path: Path = BEFORE_AFTER_CSV,
) -> list[dict[str, str]]:
    """Обрабатывает исходный журнал и сохраняет таблицу сравнения до/после в CSV."""
    with input_path.open(mode="r", encoding="utf-8") as infile:
        raw_lines = [line.rstrip("\r\n") for line in infile if line.strip()]

    records: list[dict[str, str]] = []
    for idx, raw in enumerate(raw_lines, start=1):
        normalized = normalize_log_line(raw)
        records.append(
            {
                "line_no": str(idx),
                "before": raw,
                "after": normalized,
                "changed": "YES" if raw != normalized else "NO",
            }
        )

    with csv_out_path.open(mode="w", encoding="utf-8", newline="") as outfile:
        writer = csv.DictWriter(
            outfile, fieldnames=["line_no", "before", "after", "changed"]
        )
        writer.writeheader()
        writer.writerows(records)

    return records


def generate_expected_actual_report(md_out_path: Path = EXPECTED_ACTUAL_MD) -> None:
    """Генерирует контрольную таблицу expected/actual на эталонных тестовых кейсах."""
    test_cases = [
        (
            "Двойные запятые и табуляции",
            "2025-05-01 10:15,,  operator_1  ,, 'ENR-0001' ,,  approved ",
            '2025-05-01 10:15,operator_1,"ENR-0001",approved',
        ),
        (
            "Разные стили кавычек и дата со слэшами",
            "2025/05/02 14:20 ,  operator_2 , «ENR-0002» , 'rejected' ",
            '2025-05-02 14:20,operator_2,"ENR-0002","rejected"',
        ),
        (
            "Множественные пробелы внутри значений",
            "2025.05.03   09:00 ,   operator_3  ,,,  \"ENR-0003\" ,  pending  ",
            '2025-05-03 09:00,operator_3,"ENR-0003",pending',
        ),
    ]

    lines = [
        "# Таблица проверки нормализации журнала (Expected / Actual)\n",
        "| Кейс проверки | Исходная строка (Input) | Ожидаемый результат (Expected) | Фактический результат (Actual) | Статус |",
        "| :--- | :--- | :--- | :--- | :--- |",
    ]

    for title, raw_input, expected in test_cases:
        actual = normalize_log_line(raw_input)
        status = "PASS" if actual == expected else "FAIL"
        lines.append(
            f"| {title} | `{raw_input}` | `{expected}` | `{actual}` | **{status}** |"
        )

    with md_out_path.open(mode="w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    processed = process_audit_log()
    generate_expected_actual_report()
    print(f"Обработано строк журнала: {len(processed)}")
    print(f"Сохранено сравнение до/после: {BEFORE_AFTER_CSV}")
    print(f"Сохранена таблица expected/actual: {EXPECTED_ACTUAL_MD}")
