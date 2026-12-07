# Диаграмма и проектирование класса `Enrollment` (Этап 6)

## 1. UML-диаграмма класса (Mermaid)

```mermaid
classDiagram
    class Enrollment {
        -str _enrollment_id
        -str _student_email
        -str _course_code
        -int _duration_hours
        -str _format
        -str _status
        -list~dict~ _history
        +dict ALLOWED_TRANSITIONS
        +set VALID_FORMATS
        +__init__(enrollment_id, student_email, course_code, duration_hours, course_format, status, actor)
        +str enrollment_id
        +str student_email
        +str course_code
        +int duration_hours
        +str course_format
        +str status
        +change_status(new_status, actor, comment) None
        +history() list~dict~
        +to_dict() dict
        -_record_event(action, old_value, new_value, actor, comment) None
    }

    class InvalidStatusTransitionError {
        <<ValueError>>
    }

    Enrollment ..> InvalidStatusTransitionError : raises
```

## 2. Граф состояний (State Machine) статуса заявки

```mermaid
stateDiagram-v2
    [*] --> new
    new --> pending
    new --> confirmed
    new --> cancelled
    pending --> confirmed
    pending --> cancelled
    confirmed --> paid
    confirmed --> cancelled
    paid --> cancelled
    cancelled --> [*]
```

## 3. Ключевые архитектурные решения
1. **Инкапсуляция:** все поля хранятся в закрытых атрибутах (`_status`, `_history` и др.). Ключевые идентификаторы (`enrollment_id`, `student_email`, `course_code`, `duration_hours`) доступны только на чтение через `@property`.
2. **Контролируемые мутации:** изменение `status` и `course_format` через сеттеры `@property` валидирует входные данные, проверяет разрешённые переходы и автоматически фиксирует аудит-событие.
3. **Защита истории (`history()`):** метод возвращает `copy.deepcopy(self._history)`, предотвращая случайное или намеренное изменение журнала изменений внешним кодом.
