"""
Скрипт автоматического запуска всего ETL-конвейера edu_pipeline.

Выполняет этапы 2-7 последовательно.
Ноутбук (этап 1) запускается отдельно.
"""

import os
import shutil
import subprocess
import sys


RESULTS_DIR = "results"


STEPS = [
    ("Этап 2: Очередь проверки заявок", "review_queue.py"),
    ("Этап 3: Нормализация журнала", "normalize_audit.py"),
    ("Этап 4: Создание схемы БД", "create_db.py"),
    ("Этап 4: Тестирование транзакций (rollback)", "batch_load.py"),
    ("Этап 5: ETL-загрузка данных в БД", "etl_import.py"),
    ("Этап 5: Экспорт в JSON и XML", "export_data.py"),
    ("Этап 6: Демонстрация класса Enrollment", "demo.py"),
    ("Этап 7: Диагностика кодировок", "unicode_diagnostics.py"),
    ("Этап 7: Проверка производительности", "performance_check.py"),
    ("Этап 7: Модульные тесты (unittest)", None),
]


TEST_MODULES = [
    "test_validators",
    "test_enrollment",
    "test_report",
]


REQUIRED_SCRIPTS = [
    "review_queue.py",
    "normalize_audit.py",
    "create_db.py",
    "batch_load.py",
    "etl_import.py",
    "export_data.py",
    "demo.py",
    "unicode_diagnostics.py",
    "performance_check.py",
    "test_validators.py",
    "test_enrollment.py",
    "test_report.py",
]


SOURCE_FILES = [
    "data/final/enrollments_raw.csv",
    "data/final/students.csv",
    "data/final/courses.csv",
    "data/final/audit_messy.log",
    "data/final/api_response_error.html",
    "data/final/1buggy_report.py",
    "data/final/names_cp1251.txt",
    "data/final/names_utf8.txt",
]


EXPECTED_RESULTS = [
    "edu.db",
    "rejected_enrollments.csv",
    "etl_report.txt",
    "report.json",
    "report.xml",
    "pipeline_comparison.md",
    "before_after.csv",
    "expected_actual.csv",
    "transaction_protocol.txt",
    "diagnostic_table.csv",
    "names_converted_utf8.txt",
    "performance.txt",
    "tests_green_log.txt",
]


def run_script(description, script_name):
    """Запускает Python-скрипт и проверяет код возврата."""
    print(f"\n{'=' * 60}")
    print(f" {description}")
    print(f"{'=' * 60}")

    cmd = [sys.executable, script_name]

    try:
        subprocess.run(cmd, check=True)
        print(f" УСПЕШНО: {description}")
        return True

    except subprocess.CalledProcessError as error:
        print(f" ОШИБКА при выполнении: {description}")
        print(f"Код возврата: {error.returncode}")
        return False

    except FileNotFoundError:
        print(f" ОШИБКА: Файл {script_name} не найден в текущей директории.")
        return False


def run_tests_with_log():
    """Запускает модульные тесты и сохраняет их вывод в results/tests_green_log.txt."""
    print(f"\n{'=' * 60}")
    print(" Этап 7: Модульные тесты (unittest)")
    print(f"{'=' * 60}")

    os.makedirs(RESULTS_DIR, exist_ok=True)
    log_path = os.path.join(RESULTS_DIR, "tests_green_log.txt")

    cmd = [
        sys.executable, "-m", "unittest", "-v",
        *TEST_MODULES,
    ]

    try:
        with open(log_path, "w", encoding="utf-8") as log_file:
            subprocess.run(
                cmd,
                stdout=log_file,
                stderr=subprocess.STDOUT,
                check=True,
            )

        with open(log_path, "r", encoding="utf-8") as log_file:
            print(log_file.read())

        print(f" УСПЕШНО: тесты пройдены, лог сохранен в {log_path}")
        return True

    except subprocess.CalledProcessError as error:
        print(f" ОШИБКА: тесты не пройдены. Код возврата: {error.returncode}")
        print(f"Подробности смотрите в {log_path}")
        return False


def clean_results():
    """Удаляет папку результатов, чтобы каждый запуск создавал их заново."""
    if os.path.exists(RESULTS_DIR):
        shutil.rmtree(RESULTS_DIR)
        print(f" Папка {RESULTS_DIR}/ удалена для чистого запуска.")


def check_required_files():
    """Проверяет наличие всех скриптов проекта."""
    missing = [
        file_name
        for file_name in REQUIRED_SCRIPTS
        if not os.path.exists(file_name)
    ]

    if missing:
        print(" ОШИБКА: отсутствуют файлы проекта:")
        for file_name in missing:
            print(f" - {file_name}")
        print("Запустите скрипт из корня проекта.")
        sys.exit(1)


def check_source_files():
    """Проверяет наличие исходных файлов данных."""
    missing = [
        file_name
        for file_name in SOURCE_FILES
        if not os.path.exists(file_name)
    ]

    if missing:
        print(" ОШИБКА: отсутствуют исходные файлы:")
        for file_name in missing:
            print(f" - {file_name}")
        print("Проверьте структуру папки data/ и запустите скрипт снова.")
        sys.exit(1)


def check_results():
    """Проверяет наличие всех ожидаемых файлов результатов."""
    print("\n ЧЕК-ЛИСТ РЕЗУЛЬТАТОВ:")

    missing_results = []

    for file_name in EXPECTED_RESULTS:
        file_path = os.path.join(RESULTS_DIR, file_name)

        if os.path.exists(file_path):
            print(f" [OK] {file_name}")
        else:
            print(f" [ОТСУТСТВУЕТ] {file_name}")
            missing_results.append(file_name)

    if missing_results:
        print(f"\n ВНИМАНИЕ: не созданы файлы: {', '.join(missing_results)}")
        sys.exit(1)


def main():
    print(" ЗАПУСК ПОЛНОГО КОНВЕЙЕРА edu_pipeline")
    print(f"Рабочая директория: {os.getcwd()}")

    check_required_files()
    check_source_files()
    clean_results()

    success_count = 0

    for description, script_name in STEPS:
        if script_name is None:
            success = run_tests_with_log()
        else:
            success = run_script(description, script_name)

        if success:
            success_count += 1
        else:
            print("\n КОНВЕЙЕР ОСТАНОВЛЕН ИЗ-ЗА ОШИБКИ.")
            print("Исправьте ошибку в скрипте выше и запустите run_all.py снова.")
            sys.exit(1)

    print(f"\n{'=' * 60}")
    print(f" ВСЕ ЭТАПЫ УСПЕШНО ЗАВЕРШЕНЫ! ({success_count}/{len(STEPS)})")
    print(f"{'=' * 60}")

    check_results()

    print("\n Отдельно откройте itog_kont.ipynb, перезапустите ядро")
    print("и выполните все ячейки через Run All.")


if __name__ == "__main__":
    main()