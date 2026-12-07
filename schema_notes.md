# Документация схемы базы данных `edu.db` (Этап 4)

## 1. Обзор и нормализация
База данных спроектирована в третьей нормальной форме (3НФ) на базе СУБД SQLite (DB-API 2.0).
Для обеспечения ссылочной целостности при каждом подключении выполняется `PRAGMA foreign_keys = ON;`.

## 2. Таблицы и связи

### `students` (Справочник студентов)
- `email` (`TEXT PRIMARY KEY`) — уникальный идентификатор студента в нижнем регистре, проверяется `CHECK (instr(email, '@') > 1)`.
- `full_name` (`TEXT NOT NULL`) — ФИО студента.
- `phone` (`TEXT`) — контактный телефон.
- `registered_at` (`TEXT NOT NULL`) — дата регистрации.

### `courses` (Справочник курсов)
- `course_code` (`TEXT PRIMARY KEY`) — уникальный код курса в верхнем регистре (например, `PY-101`).
- `title` (`TEXT NOT NULL`) — наименование курса.
- `price` (`REAL NOT NULL`) — стоимость обучения (`CHECK (price >= 0)`).
- `default_format` (`TEXT NOT NULL`) — формат по умолчанию (`online`, `offline`, `hybrid`).

### `enrollments` (Заявки на обучение)
- `enrollment_id` (`TEXT PRIMARY KEY`) — уникальный идентификатор заявки, обеспечивающий идемпотентность повторной загрузки.
- `student_email` (`TEXT NOT NULL`) — внешний ключ на `students(email)` (`ON DELETE RESTRICT`).
- `course_code` (`TEXT NOT NULL`) — внешний ключ на `courses(course_code)` (`ON DELETE RESTRICT`).
- `status` (`TEXT NOT NULL`) — статус заявки (`new`, `pending`, `confirmed`, `paid`, `cancelled`).
- `created_at` (`TEXT NOT NULL`) — дата создания заявки в формате `YYYY-MM-DD`.
- `duration_hours` (`INTEGER NOT NULL`) — длительность обучения в часах (`CHECK (duration_hours > 0)`).
- `format` (`TEXT NOT NULL`) — итоговый формат обучения (`online`, `offline`, `hybrid`).

## 3. Индексы и безопасность
- Созданы индексы `idx_enrollments_student`, `idx_enrollments_course`, `idx_enrollments_status` для ускорения аналитических выборок и `JOIN`.
- Все запросы в `queries.py` используют параметризованные плейсхолдеры (`?` и `:named`), что исключает SQL-инъекции.
