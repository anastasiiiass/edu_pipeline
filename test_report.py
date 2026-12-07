"""
Регрессионные тесты для fixed_report.py (Этап 7).
Проверяют каждый устранённый дефект из incident_report.md.
"""

from copy import deepcopy
import unittest

from fixed_report import build_summary_report


class TestFixedReportRegression(unittest.TestCase):
    """Регрессионные тесты исправленного модуля отчётности."""

    def test_regression_def01_no_input_mutation(self) -> None:
        source = [
            {"course_code": "py-101", "status": "NEW", "duration_hours": "40"},
            {"course_code": "sql-202", "status": "Paid", "duration_hours": 20},
        ]
        snapshot = deepcopy(source)
        _ = build_summary_report(source)
        self.assertEqual(source, snapshot, "Входные данные не должны мутироваться")

    def test_regression_def02_empty_list_no_zero_division(self) -> None:
        report = build_summary_report([])
        self.assertEqual(report["total_records"], 0)
        self.assertEqual(report["avg_duration"], 0.0)

    def test_regression_def03_missing_and_invalid_fields(self) -> None:
        dirty = [
            {"course_code": None, "status": None, "duration_hours": "invalid"},
            {},
        ]
        report = build_summary_report(dirty)
        self.assertEqual(report["total_records"], 2)
        self.assertEqual(report["avg_duration"], 0.0)
        self.assertEqual(report["by_course"]["UNKNOWN"]["count"], 2)

    def test_regression_def04_correct_aggregation(self) -> None:
        data = [
            {"course_code": "PY-101", "status": "new", "duration_hours": 40},
            {"course_code": "PY-101", "status": "paid", "duration_hours": 20},
        ]
        report = build_summary_report(data)
        self.assertEqual(report["avg_duration"], 30.0)
        self.assertEqual(report["by_course"]["PY-101"]["total_hours"], 60)


if __name__ == "__main__":
    unittest.main(verbosity=2)
