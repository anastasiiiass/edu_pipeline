"""
Скрипт автоматического запуска всего ETL-конвейера edu_pipeline.
Выполняет этапы 2-7 последовательно. Ноутбук (Этап 1) запускается отдельно.
"""

import subprocess
import sys
import os

# Список скриптов в строгом порядке выполнения
STEPS = [
    ("Этап 2: Очередь проверки заявок", "review_queue.py"),
    ("Этап 3: Нормализация журнала", "normalize_audit.py"),
    ("Этап 4: Создание схемы БД", "create_db.py"),
    ("Этап 4: Тестирование транзакций (rollback)", "batch_load.py"),
    ("Этап 5: ETL-загрузка данных в БД", "etl_import.py"),
    ("Этап 5: Экспорт в JSON и XML", "export_data.py"),
    ("Этап 6: Демонстрация класса Enrollment", "demo.py"),
    ("Этап 7: Диагностика кодировок", "unicode_diagnostics.py"),
    ("Этап 7: Модульные тесты (unittest)", None) # Особый случай
]

def run_script(description, script_name):
    """Запускает Python-скрипт и проверяет код возврата."""
    print(f"\n{'='*60}")
    print(f" {description}")
    print(f"{'='*60}")
    
    if script_name is None:
        # Запуск тестов через unittest
        cmd = [sys.executable, "-m", "unittest", "-v", 
               "test_validators.py", "test_enrollment.py", "test_report.py"]
    else:
        cmd = [sys.executable, script_name]

    try:
        # Запускаем в том же окружении, наследуя вывод в консоль
        result = subprocess.run(cmd, check=True)
        print(f" УСПЕШНО: {description}")
        return True
    except subprocess.CalledProcessError as e:
        print(f" ОШИБКА при выполнении: {description}")
        print(f"Код возврата: {e.returncode}")
        return False
    except FileNotFoundError:
        print(f" ОШИБКА: Файл {script_name} не найден в текущей директории!")
        return False

def main():
    print(" ЗАПУСК ПОЛНОГО КОНВЕЙЕРА edu_pipeline")
    print(f"Рабочая директория: {os.getcwd()}")
    
    # Проверяем, что мы находимся в корне проекта (ищем etl_import.py)
    if not os.path.exists("etl_import.py"):
        print(" ОШИБКА: Вы запускаете скрипт не из корня проекта!")
        print("Перейдите в папку, где лежат остальные .py файлы, и попробуйте снова.")
        sys.exit(1)

    success_count = 0
    for desc, script in STEPS:
        if run_script(desc, script):
            success_count += 1
        else:
            print("\n КОНВЕЙЕР ОСТАНОВЛЕН ИЗ-ЗА ОШИБКИ.")
            print("Исправьте ошибку в скрипте выше и запустите run_all.py снова.")
            sys.exit(1)

    print(f"\n{'='*60}")
    print(f" ВСЕ ЭТАПЫ УСПЕШНО ЗАВЕРШЕНЫ! ({success_count}/{len(STEPS)})")
    print(f"{'='*60}")
    print("Проверьте появившиеся файлы: edu.db, report.json, report.xml,")
    print("rejected_enrollments.csv, before_after.csv, diagnostic_table.csv.")
    print("Не забудьте отдельно выполнить Run All в report_enrollments.ipynb!")

if __name__ == "__main__":
    main()