"""
Модульные тесты для validators.py и normalize_audit.py (Этап 7).
"""

import unittest

from normalize_audit import normalize_log_line
from validators import (
    validate_course_code,
    validate_date,
    validate_duration,
    validate_email,
    validate_enrollment_id,
    validate_enrollment_record,
    validate_format,
    validate_status,
)


class TestValidatorsAndNormalize(unittest.TestCase):
    """Набор модульных тестов валидации и нормализации."""

    def test_01_valid_enrollment_id(self) -> None:
        ok, msg = validate_enrollment_id("ENR-0042")
        self.assertTrue(ok)
        self.assertEqual(msg, "OK")

    def test_02_invalid_enrollment_id_lowercase(self) -> None:
        ok, msg = validate_enrollment_id("enr-0042")
        self.assertFalse(ok)
        self.assertIn("Некорректный формат ID", msg)

    def test_03_empty_enrollment_id(self) -> None:
        ok, msg = validate_enrollment_id("   ")
        self.assertFalse(ok)
        self.assertIn("Пустой", msg)

    def test_04_valid_email(self) -> None:
        ok, _ = validate_email("Student.Name+1@Nord-Class.ru")
        self.assertTrue(ok)

    def test_05_invalid_email_double_dot(self) -> None:
        ok, msg = validate_email("user@domain..ru")
        self.assertFalse(ok)
        self.assertIn("Двойная точка", msg)

    def test_06_valid_course_code(self) -> None:
        ok, _ = validate_course_code("PY-101")
        self.assertTrue(ok)

    def test_07_invalid_course_code(self) -> None:
        ok, _ = validate_course_code("PYTHON_BASIC")
        self.assertFalse(ok)

    def test_08_valid_date_consistent_separators(self) -> None:
        self.assertTrue(validate_date("2025-05-12")[0])
        self.assertTrue(validate_date("2025/05/12")[0])

    def test_09_invalid_date_mixed_separators_backref(self) -> None:
        # Проверка работы обратной ссылки (?P=sep)
        ok, msg = validate_date("2025-05/12")
        self.assertFalse(ok)
        self.assertIn("разделители", msg)

    def test_10_invalid_duration_zero_and_negative(self) -> None:
        self.assertFalse(validate_duration("0")[0])
        self.assertFalse(validate_duration("-15")[0])
        self.assertFalse(validate_duration("abc")[0])

    def test_11_valid_duration(self) -> None:
        self.assertTrue(validate_duration("40")[0])

    def test_12_status_and_format_validation(self) -> None:
        self.assertTrue(validate_status("CONFIRMED")[0])
        self.assertFalse(validate_status("unknown_state")[0])
        self.assertTrue(validate_format("")[0])
        self.assertFalse(validate_format("telepathy")[0])

    def test_13_full_record_validation(self) -> None:
        valid_row = {
            "id": "ENR-0100",
            "email": "ivan@example.com",
            "course": "PY-101",
            "status": "new",
            "date": "2025-05-01",
            "hours": "36",
            "format": "online",
        }
        ok, errors = validate_enrollment_record(valid_row)
        self.assertTrue(ok)
        self.assertEqual(errors, [])

    def test_14_normalize_audit_line_quotes_and_commas(self) -> None:
        raw = "2025/05/01   12:00 ,,  op_1 ,, «ENR-0001» , 'new' "
        expected = '2025-05-01 12:00,op_1,"ENR-0001","new"'
        self.assertEqual(normalize_log_line(raw), expected)


if __name__ == "__main__":
    unittest.main(verbosity=2)
