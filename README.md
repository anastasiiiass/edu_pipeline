========================================================================
ПРОЕКТ EDU_PIPELINE — КОНТУР ОБРАБОТКИ ЗАЯВОК «НОРД-КЛАСС»
========================================================================

ТРЕБОВАНИЯ К ОКРУЖЕНИЮ:
- Python 3.10+
- Jupyter / pandas (для запуска Этапа 1 — report_enrollments.ipynb)
- Исходные данные должны находиться в ../data/final/ без изменений.

ПОШАГОВЫЙ ЗАПУСК ПРОЕКТА С ЧИСТОГО СОСТОЯНИЯ (из папки edu_pipeline/):

1. Этап 1 — Аналитический отчёт (Jupyter Notebook):
   jupyter nbconvert --to notebook --execute --inplace report_enrollments.ipynb
   (либо открыть report_enrollments.ipynb и выполнить Kernel -> Restart & Run All)

2. Этап 2 — Очередь проверки заявок и сравнение конвейеров:
   python review_queue.py

3. Этап 3 — Валидация и нормализация журнала операторов:
   python normalize_audit.py
   Артефакты: before_after.csv, expected_actual_audit.md

4. Этап 4 — Создание БД SQLite, загрузка справочников и тест транзакций:
   python create_db.py
   python batch_load.py
   Артефакты: edu.db, transaction_protocol.txt

5. Этап 5 — ETL-импорт заявок и экспорт агрегатов в JSON / XML:
   python etl_import.py
   python export_data.py
   Артефакты: rejected_enrollments.csv, etl_report.txt, report.json, report.xml

6. Этап 6 — Демонстрация доменного класса заявки с историей:
   python demo.py

7. Этап 7 — Запуск всех модульных и регрессионных тестов + диагностика кодировок:
   python -m unittest discover -v -p "test_*.py"
   python unicode_diagnostics.py
   Артефакты: diagnostic_table.csv, encoding_report.md, performance.txt
========================================================================
