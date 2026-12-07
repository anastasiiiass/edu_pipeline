"""
Демонстрационный сценарий работы с классом Enrollment (Этап 6).

Показывает:
1. Создание заявки и цепочку допустимых переходов статусов.
2. Блокировку недопустимого перехода статуса через @property / change_status().
3. Защищённость истории изменений: изменение копии из history() не меняет оригинал.
"""

from enrollment import Enrollment, InvalidStatusTransitionError


def run_demo() -> None:
    """Выполняет пошаговую демонстрацию возможностей класса Enrollment."""
    print("=== Демонстрация класса Enrollment (Этап 6) ===\n")

    # 1. Создание заявки
    app = Enrollment(
        enrollment_id="ENR-1001",
        student_email="petrov@example.com",
        course_code="PY-101",
        duration_hours=40,
        course_format="online",
    )
    print(f"1. Создана заявка: {app}")

    # 2. Допустимые переходы статусов и изменение формата
    app.status = "pending"
    app.course_format = "hybrid"
    app.change_status("confirmed", actor="manager_anna", comment="Договор согласован")
    app.status = "paid"
    print(f"2. После цепочки валидных изменений: {app}")

    # 3. Попытка недопустимого перехода (из paid обратно в new)
    print("\n3. Проверка защиты от недопустимого перехода (paid -> new):")
    try:
        app.status = "new"
    except InvalidStatusTransitionError as exc:
        print(f"   Ожидаемо перехвачено исключение: {exc}")

    # 4. Проверка защищённости истории (инкапсуляция)
    print("\n4. Проверка иммутабельности history():")
    exported_history = app.history()
    exported_history.clear()  # Пытаемся очистить полученный список извне
    assert len(app.history()) == 5, "Ошибка инкапсуляции: история внутри объекта была очищена!"
    print(f"   Внешняя копия очищена (len={len(exported_history)}), но внутри объекта сохранено записей: {len(app.history())}")

    print("\n5. Полный журнал истории заявки:")
    for idx, event in enumerate(app.history(), start=1):
        print(
            f"   {idx}. [{event['timestamp_utc']}] {event['action']}: "
            f"{event['old_value']} -> {event['new_value']} (actor={event['actor']})"
        )


if __name__ == "__main__":
    run_demo()
