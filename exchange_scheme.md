# Схема обмена данными с внешними системами (Этап 5)

## 1. Общая архитектура интеграции
После завершения ETL-загрузки в `edu.db` модуль `export_data.py` формирует витрину агрегатов по курсам (`fetch_course_summary`) и экспортирует её в два целевых формата:
- **`report.json`** — для современной аналитической / CRM-системы (UTF-8).
- **`report.xml`** — для унаследованной учётной / ERP-системы (UTF-8, XML 1.0).

## 2. Контракт JSON (`report.json`)
```json
{
  "platform": "НОРД-Класс",
  "generated_at_utc": "2026-12-07T09:00:00Z",
  "total_courses": 5,
  "total_enrollments": 12,
  "total_revenue": 180000.0,
  "courses": [
    {
      "course_code": "PY-101",
      "title": "Python базовый",
      "price": 15000.0,
      "enrollments_count": 4,
      "total_hours": 160,
      "estimated_revenue": 60000.0
    }
  ]
}
```

## 3. Контракт XML (`report.xml`)
```xml
<?xml version='1.0' encoding='utf-8'?>
<nord_class_report generated_at_utc="2026-12-07T09:00:00Z" total_courses="5">
  <courses>
    <course code="PY-101">
      <title>Python базовый</title>
      <price>15000.00</price>
      <enrollments_count>4</enrollments_count>
      <total_hours>160</total_hours>
      <estimated_revenue>60000.00</estimated_revenue>
    </course>
  </courses>
</nord_class_report>
```

## 4. Защитная обработка внешних ответов
Внешние HTTP-шлюзы при сбоях (502 Bad Gateway, 504 Timeout, 404) часто возвращают HTML-страницу даже при ожидании JSON (пример — `data/final/api_response_error.html`).
Функция `parse_external_api_response()` выполняет многоступенчатую проверку **до** вызова `json.loads()`:
1. Проверка на пустое тело ответа.
2. Проверка заголовка `Content-Type` на наличие подстроки `json`.
3. Проверка сигнатуры начала документа (`<!doctype html`, `<html`, `<`) для отсечения HTML/XML.
4. Проверка допустимого стартового символа JSON (`{` или `[`).
