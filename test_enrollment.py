"""
Модульные тесты для доменного класса Enrollment (Этап 7).
"""

import unittest

from enrollment import Enrollment, InvalidStatusTransitionError


class TestEnrollmentClass(unittest.TestCase):
    """Тестирование инкапсуляции, переходов статусов и истории."""

    def setUp(self) -> None:
        self.enrollment = Enrollment(
            enrollment_id="ENR-2001",
            student_email="anna@example.com",
            course_code="SQL-201",
            duration_hours=24,
            course_format="online",
        )

    def test_initial_state_and_history(self) -> None:
        self.assertEqual(self.enrollment.status, "new")
        hist = self.enrollment.history()
        self.assertEqual(len(hist), 1)
        self.assertEqual(hist[0]["action"], "created")

    def test_valid_lifecycle_transitions(self) -> None:
        self.enrollment.status = "pending"
        self.enrollment.status = "confirmed"
        self.enrollment.status = "paid"
        self.assertEqual(self.enrollment.status, "paid")
        self.assertEqual(len(self.enrollment.history()), 4)

    def test_invalid_transition_raises_error(self) -> None:
        with self.assertRaises(InvalidStatusTransitionError):
            self.enrollment.status = "paid"  # Нельзя из new сразу в paid

    def test_terminal_cancelled_blocks_changes(self) -> None:
        self.enrollment.status = "cancelled"
        with self.assertRaises(InvalidStatusTransitionError):
            self.enrollment.status = "new"
        with self.assertRaises(InvalidStatusTransitionError):
            self.enrollment.course_format = "offline"

    def test_history_returns_defensive_copy(self) -> None:
        copy1 = self.enrollment.history()
        copy1.append({"action": "hacked"})
        copy1[0]["actor"] = "intruder"

        fresh = self.enrollment.history()
        self.assertEqual(len(fresh), 1)
        self.assertEqual(fresh[0]["actor"], "system")


if __name__ == "__main__":
    unittest.main(verbosity=2)
