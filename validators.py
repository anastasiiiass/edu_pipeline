"""
Модуль входной валидации полей заявок и записей журнала (Этап 3).

Использует строгую проверку через re.fullmatch, именованные группы (?P<name>...)
и обратные ссылки (?P=name) для обеспечения целостности данных и трассировки причин отказа.
"""

import re
from typing import Any


# 1. Идентификатор заявки: префикс из 2-4 заглавных букв, дефис, 3-6 цифр (например, ENR-0042)
ENROLLMENT_ID_RE = re.compile(
    r"^(?P<prefix>[A-Z]{2,4})-(?P<number>\d{3,6})$"
)

# 2. E-mail студента: локальная часть, @, домен, зона от 2 символов
EMAIL_RE = re.compile(
    r"^(?P<local>[a-zA-Z0-9._%+-]+)@(?P<domain>[a-zA-Z0-9.-]+)\.(?P<tld>[a-zA-Z]{2,})$"
)

# 3. Код курса: заглавные буквы, дефис и цифры (например, PY-101, SQL-202)
COURSE_CODE_RE = re.compile(
    r"^(?P<dept>[A-Z]{2,6})-(?P<level>\d{2,4})$"
)

# 4. Дата в формате YYYY-MM-DD (проверка структуры года, месяца 01-12 и дня 01-31)
ISO_DATE_RE = re.compile(
    r"^(?P<year>20\d{2})-(?P<month>0[1-9]|1[0-2])-(?P<day>0[1-9]|[12]\d|3[01])$"
)

# 5. Временная метка с одинаковыми разделителями даты (обратная ссылка (?P=sep))
# Принимает только 2025-05-01 или 2025/05/01, но отклоняет смешанные 2025-05/01
CONSISTENT_DATE_RE = re.compile(
    r"^(?P<year>20\d{2})(?P<sep>[-/.])(?P<month>0[1-9]|1[0-2])(?P=sep)(?P<day>0[1-9]|[12]\d|3[01])$"
)

# 6. Строка в парных кавычках с обратной ссылкой (?P=quote):
# гарантирует, что открывающая и закрывающая кавычки совпадают ('...' или "...")
QUOTED_TOKEN_RE = re.compile(
    r"^(?P<quote>['\"])(?P<content>.*?)(?P=quote)$"
)

# 7. Длительность в часах: целое положительное число от 1 до 999
DURATION_RE = re.compile(
    r"^(?P<hours>[1-9]\d{0,2})$"
)

ALLOWED_STATUSES = {"new", "pending", "confirmed", "paid", "cancelled"}
ALLOWED_FORMATS = {"online", "offline", "hybrid", ""}


def validate_enrollment_id(value: str) -> tuple[bool, str]:
    """Проверяет формат идентификатора заявки."""
    cleaned = value.strip()
    if not cleaned:
        return False, "Пустой идентификатор заявки"
    if not ENROLLMENT_ID_RE.fullmatch(cleaned):
        return False, f"Некорректный формат ID заявки: '{cleaned}' (ожидается XX-000)"
    return True, "OK"


def validate_email(value: str) -> tuple[bool, str]:
    """Проверяет синтаксис e-mail студента с помощью именованных групп."""
    cleaned = value.strip().lower()
    if not cleaned:
        return False, "Отсутствует e-mail студента"
    match = EMAIL_RE.fullmatch(cleaned)
    if not match:
        return False, f"Невалидный e-mail: '{cleaned}'"
    if ".." in match.group("domain"):
        return False, f"Двойная точка в домене e-mail: '{cleaned}'"
    return True, "OK"


def validate_course_code(value: str) -> tuple[bool, str]:
    """Проверяет формат кода курса."""
    cleaned = value.strip().upper()
    if not cleaned:
        return False, "Не указан код курса"
    if not COURSE_CODE_RE.fullmatch(cleaned):
        return False, f"Некорректный код курса: '{cleaned}'"
    return True, "OK"


def validate_date(value: str) -> tuple[bool, str]:
    """Проверяет корректность даты и согласованность разделителей через обратную ссылку."""
    cleaned = value.strip()
    if not cleaned:
        return False, "Пустая дата создания"
    # Поддержка даты с временем (берем первую часть до пробела или T)
    date_part = re.split(r"[T\s]", cleaned)[0]
    if not CONSISTENT_DATE_RE.fullmatch(date_part):
        return False, f"Неверный формат даты или разные разделители: '{cleaned}'"
    return True, "OK"


def validate_duration(value: str) -> tuple[bool, str]:
    """Проверяет, что длительность в часах — положительное целое число."""
    cleaned = value.strip()
    if not cleaned:
        return False, "Не указана длительность в часах"
    if not DURATION_RE.fullmatch(cleaned):
        return False, f"Некорректная длительность (ожидается целое > 0): '{cleaned}'"
    return True, "OK"


def validate_status(value: str) -> tuple[bool, str]:
    """Проверяет допустимость статуса заявки."""
    cleaned = value.strip().lower()
    if cleaned not in ALLOWED_STATUSES:
        return False, f"Неизвестный статус заявки: '{cleaned}'"
    return True, "OK"


def validate_format(value: str) -> tuple[bool, str]:
    """Проверяет допустимость формата обучения (допускается пустое значение для подстановки)."""
    cleaned = value.strip().lower()
    if cleaned not in ALLOWED_FORMATS:
        return False, f"Недопустимый формат обучения: '{cleaned}'"
    return True, "OK"


def validate_enrollment_record(row: dict[str, Any]) -> tuple[bool, list[str]]:
    """
    Комплексная валидация словаря заявки.
    Возвращает (is_valid, список_причин_отказа).
    """
    keys = list(row.keys())
    k_id, k_email, k_course, k_status, k_date, k_hours, k_format = keys[:7]

    checks = [
        validate_enrollment_id(str(row.get(k_id, ""))),
        validate_email(str(row.get(k_email, ""))),
        validate_course_code(str(row.get(k_course, ""))),
        validate_status(str(row.get(k_status, ""))),
        validate_date(str(row.get(k_date, ""))),
        validate_duration(str(row.get(k_hours, ""))),
        validate_format(str(row.get(k_format, ""))),
    ]

    errors = [msg for ok, msg in checks if not ok]
    return (len(errors) == 0), errors
