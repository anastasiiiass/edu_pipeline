"""
Модуль доменной модели заявки на обучение (Этап 6).

Реализует класс Enrollment с инкапсуляцией состояния, контролем допустимых
переходов статусов через @property и защищённой историей изменений.
"""

from copy import deepcopy
from datetime import datetime, timezone
from typing import Any


class InvalidStatusTransitionError(ValueError):
    """Исключение при попытке выполнить недопустимый переход статуса заявки."""


class Enrollment:
    """
    Доменный класс заявки студента на курс.

    Инкапсулирует состояние заявки, контролирует жизненный цикл статусов
    и ведёт защищённый журнал всех изменений.
    """

    ALLOWED_TRANSITIONS: dict[str, set[str]] = {
        "new": {"pending", "confirmed", "cancelled"},
        "pending": {"confirmed", "cancelled"},
        "confirmed": {"paid", "cancelled"},
        "paid": {"cancelled"},
        "cancelled": set(),  # Терминальный статус: переходы запрещены
    }

    VALID_FORMATS: set[str] = {"online", "offline", "hybrid"}

    def __init__(
        self,
        enrollment_id: str,
        student_email: str,
        course_code: str,
        duration_hours: int,
        course_format: str = "online",
        status: str = "new",
        actor: str = "system",
    ) -> None:
        """Инициализирует экземпляр заявки и записывает начальное событие в историю."""
        if not enrollment_id or not enrollment_id.strip():
            raise ValueError("Идентификатор заявки не может быть пустым")
        if "@" not in student_email:
            raise ValueError(f"Некорректный e-mail студента: {student_email}")
        if not course_code or not course_code.strip():
            raise ValueError("Код курса не может быть пустым")
        if not isinstance(duration_hours, int) or duration_hours <= 0:
            raise ValueError("Длительность курса должна быть положительным целым числом")

        norm_format = course_format.strip().lower()
        if norm_format not in self.VALID_FORMATS:
            raise ValueError(f"Недопустимый формат обучения: {course_format}")

        norm_status = status.strip().lower()
        if norm_status not in self.ALLOWED_TRANSITIONS:
            raise ValueError(f"Неизвестный начальный статус: {status}")

        self._enrollment_id: str = enrollment_id.strip()
        self._student_email: str = student_email.strip().lower()
        self._course_code: str = course_code.strip().upper()
        self._duration_hours: int = duration_hours
        self._format: str = norm_format
        self._status: str = norm_status
        self._history: list[dict[str, Any]] = []

        self._record_event(
            action="created",
            old_value=None,
            new_value=self._status,
            actor=actor,
            comment="Заявка создана",
        )

    @property
    def enrollment_id(self) -> str:
        """Возвращает уникальный идентификатор заявки (только для чтения)."""
        return self._enrollment_id

    @property
    def student_email(self) -> str:
        """Возвращает e-mail студента (только для чтения)."""
        return self._student_email

    @property
    def course_code(self) -> str:
        """Возвращает код курса (только для чтения)."""
        return self._course_code

    @property
    def duration_hours(self) -> int:
        """Возвращает длительность обучения в часах."""
        return self._duration_hours

    @property
    def course_format(self) -> str:
        """Возвращает текущий формат обучения."""
        return self._format

    @course_format.setter
    def course_format(self, new_format: str) -> None:
        """Изменяет формат обучения с проверкой допустимости и записью в историю."""
        norm_fmt = new_format.strip().lower()
        if norm_fmt not in self.VALID_FORMATS:
            raise ValueError(f"Недопустимый формат обучения: {new_format}")
        if self._status == "cancelled":
            raise InvalidStatusTransitionError("Нельзя менять формат отменённой заявки")
        if norm_fmt != self._format:
            old_fmt = self._format
            self._format = norm_fmt
            self._record_event(
                action="format_changed",
                old_value=old_fmt,
                new_value=norm_fmt,
                actor="operator",
                comment="Изменён формат обучения",
            )

    @property
    def status(self) -> str:
        """Возвращает текущий статус заявки."""
        return self._status

    @status.setter
    def status(self, new_status: str) -> None:
        """Устанавливает новый статус заявки с проверкой графа допустимых переходов."""
        self.change_status(new_status=new_status, actor="operator")

    def change_status(
        self, new_status: str, actor: str = "operator", comment: str = ""
    ) -> None:
        """
        Выполняет контролируемый перевод заявки в новый статус.
        Генерирует InvalidStatusTransitionError при нарушении правил жизненного цикла.
        """
        target = new_status.strip().lower()
        if target not in self.ALLOWED_TRANSITIONS:
            raise InvalidStatusTransitionError(f"Неизвестный целевой статус: '{new_status}'")

        if target == self._status:
            return

        allowed_next = self.ALLOWED_TRANSITIONS[self._status]
        if target not in allowed_next:
            raise InvalidStatusTransitionError(
                f"Запрещённый переход статуса: '{self._status}' -> '{target}'. "
                f"Допустимые переходы: {sorted(allowed_next) if allowed_next else 'нет (терминальный статус)'}"
            )

        old_status = self._status
        self._status = target
        self._record_event(
            action="status_changed",
            old_value=old_status,
            new_value=target,
            actor=actor,
            comment=comment or f"Статус изменён: {old_status} -> {target}",
        )

    def _record_event(
        self,
        action: str,
        old_value: Any,
        new_value: Any,
        actor: str,
        comment: str,
    ) -> None:
        """Добавляет внутреннюю запись в защищённый журнал истории."""
        self._history.append(
            {
                "timestamp_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                "action": action,
                "old_value": old_value,
                "new_value": new_value,
                "actor": actor,
                "comment": comment,
            }
        )

    def history(self) -> list[dict[str, Any]]:
        """
        Возвращает глубокую копию истории изменений заявки.
        Мутация возвращённого списка или его элементов не затрагивает внутреннее состояние объекта.
        """
        return deepcopy(self._history)

    def to_dict(self) -> dict[str, Any]:
        """Сериализует текущее состояние заявки в словарь."""
        return {
            "enrollment_id": self._enrollment_id,
            "student_email": self._student_email,
            "course_code": self._course_code,
            "status": self._status,
            "duration_hours": self._duration_hours,
            "format": self._format,
            "history_length": len(self._history),
        }

    def __repr__(self) -> str:
        return (
            f"Enrollment(id={self._enrollment_id!r}, course={self._course_code!r}, "
            f"status={self._status!r}, format={self._format!r})"
        )
