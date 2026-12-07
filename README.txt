================================================================================
ПРОЕКТ EDU_PIPELINE — КОНТУР ОБРАБОТКИ ЗАЯВОК ОБРАЗОВАТЕЛЬНОЙ ПЛАТФОРМЫ
================================================================================

1. ОПИСАНИЕ И АРХИТЕКТУРА ПРОЕКТА
Проект представляет собой ETL- и аналитический контур обработки заявок на базе Python 3.10+ без внешних зависимостей.

2. СТРУКТУРА РЕПОЗИТОРИЯ
├── data/final/                     # Исходные файлы данных и логов
├── results/                        # Отчеты и витрины данных
├── review_queue.py / pipeline_comparison.md  # Логика очередей
├── validators.py / normalize_audit.py        # Обработка и нормализация логов
├── create_db.py / queries.py / batch_load.py # Схема и работа с БД SQLite
├── etl_import.py / export_data.py            # ETL-конвейер и экспорт
├── demo.py / test_*.py                       # Демонстрация и набор тестов
├── .gitignore / README.txt                 # Служебные файлы

3. ПОШАГОВЫЙ ЗАПУСК ПРОЕКТА
Команды для выполнения из корневой директории репозитория:
    jupyter nbconvert --to notebook --execute --inplace results/report_enrollments.ipynb
    python review_queue.py
    python normalize_audit.py
    python create_db.py && python batch_load.py
    python etl_import.py && python export_data.py
    python demo.py
    python -m unittest discover -v -p "test_*.py"
================================================================================
