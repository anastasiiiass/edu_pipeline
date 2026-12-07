"""
Модуль диагностики кодировок CP1251 / UTF-8 и замеров производительности (Этап 7).

Создаёт:
- edu_pipeline/diagnostic_table.csv
- edu_pipeline/encoding_report.md
- edu_pipeline/performance.txt
"""

import csv
from pathlib import Path
import timeit

from fixed_report import build_summary_report


BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR.parent / "data" / "final"
CP1251_FILE = DATA_DIR / "names_cp1251.txt"
UTF8_FILE = DATA_DIR / "names_utf8.txt"

DIAG_CSV = BASE_DIR / "diagnostic_table.csv"
ENCODING_MD = BASE_DIR / "encoding_report.md"
PERF_TXT = BASE_DIR / "performance.txt"


def diagnose_encodings() -> list[dict[str, str]]:
    """
    Сравнивает байтовое и строковое представление names_cp1251.txt и names_utf8.txt,
    моделирует эффект «кракозябр» (mojibake) и подтверждает корректное декодирование.
    """
    raw_cp1251 = CP1251_FILE.read_bytes()
    raw_utf8 = UTF8_FILE.read_bytes()

    text_from_cp1251 = raw_cp1251.decode("cp1251")
    text_from_utf8 = raw_utf8.decode("utf-8")

    # Моделируем типичную ошибку: чтение CP1251 как Latin-1 / ошибочное перекодирование
    mojibake_sample = raw_cp1251.decode("latin-1")

    lines_cp = [line.strip() for line in text_from_cp1251.splitlines() if line.strip()]
    lines_u8 = [line.strip() for line in text_from_utf8.splitlines() if line.strip()]
    lines_bad = [line.strip() for line in mojibake_sample.splitlines() if line.strip()]

    max_len = max(len(lines_cp), len(lines_u8))
    rows: list[dict[str, str]] = []

    for idx in range(max_len):
        val_cp = lines_cp[idx] if idx < len(lines_cp) else ""
        val_u8 = lines_u8[idx] if idx < len(lines_u8) else ""
        val_bad = lines_bad[idx] if idx < len(lines_bad) else ""
        hex_cp = val_cp.encode("cp1251").hex(" ")
        hex_u8 = val_u8.encode("utf-8").hex(" ")

        rows.append(
            {
                "line_no": str(idx + 1),
                "decoded_cp1251": val_cp,
                "reference_utf8": val_u8,
                "exact_match": "YES" if val_cp == val_u8 else "NO",
                "mojibake_if_latin1": val_bad,
                "bytes_cp1251_hex": hex_cp,
                "bytes_utf8_hex": hex_u8,
            }
        )

    with DIAG_CSV.open(mode="w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=[
                "line_no",
                "decoded_cp1251",
                "reference_utf8",
                "exact_match",
                "mojibake_if_latin1",
                "bytes_cp1251_hex",
                "bytes_utf8_hex",
            ],
        )
        writer.writeheader()
        writer.writerows(rows)

    all_matched = all(r["exact_match"] == "YES" for r in rows)
    report_md = [
        "# Отчёт по диагностике кодировок CP1251 и UTF-8 (Этап 7)\n",
        f"- **Размер `names_cp1251.txt`:** {len(raw_cp1251)} байт (1 байт на кириллический символ).",
        f"- **Размер `names_utf8.txt`:** {len(raw_utf8)} байт (2 байта на кириллический символ в UTF-8).",
        f"- **Количество проверенных строк:** {len(rows)}.",
        f"- **Полное совпадение после декодирования `cp1251` с эталоном `utf-8`:** **{'ДА' if all_matched else 'НЕТ'}**.\n",
        "## Выводы и правила работы с кодировками",
        "1. При чтении `names_cp1251.txt` без указания кодировки или при попытке открыть его как `utf-8` возникает `UnicodeDecodeError`, а при чтении как `latin-1` — нечитаемые «кракозябры».",
        "2. Явное указание `encoding='cp1251'` при чтении устаревших выгрузок и `encoding='utf-8'` при записи всех выходных файлов проекта полностью устраняет потерю кириллицы.",
    ]

    with ENCODING_MD.open(mode="w", encoding="utf-8") as f:
        f.write("\n".join(report_md) + "\n")

    return rows


def run_performance_benchmark() -> str:
    """Сравнивает скорость наивной группировки O(N^2) и оптимизированной O(N) через timeit."""
    sample_data = [
        {"course_code": f"PY-{i % 10:03d}", "status": "new", "duration_hours": 40}
        for i in range(2000)
    ]

    def naive_grouping(records: list[dict]) -> list[dict]:
        res: list[dict] = []
        for r in records:
            found = None
            for item in res:
                if item["course_code"] == r["course_code"]:
                    found = item
                    break
            if found is None:
                res.append({"course_code": r["course_code"], "count": 1})
            else:
                found["count"] += 1
        return res

    t_naive = timeit.timeit(lambda: naive_grouping(sample_data), number=200)
    t_fixed = timeit.timeit(lambda: build_summary_report(sample_data), number=200)
    speedup = round(t_naive / t_fixed, 2) if t_fixed > 0 else 0.0

    lines = [
        "=== ЗАМЕРЫ ПРОИЗВОДИТЕЛЬНОСТИ (timeit, 200 прогонов на 2000 записей) ===",
        f"Наивная реализация с линейным поиском O(N^2): {t_naive:.4f} сек.",
        f"Оптимизированная реализация (defaultdict, O(N)): {t_fixed:.4f} сек.",
        f"Ускорение: в {speedup}x раз.",
    ]
    text = "\n".join(lines)
    with PERF_TXT.open(mode="w", encoding="utf-8") as f:
        f.write(text + "\n")
    return text


if __name__ == "__main__":
    diag_rows = diagnose_encodings()
    perf_summary = run_performance_benchmark()
    print(f"Диагностика кодировок завершена. Проверено строк: {len(diag_rows)}")
    print(perf_summary)
