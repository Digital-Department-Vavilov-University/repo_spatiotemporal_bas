# Пространственно-временной анализ продуктивности угодий с данными БАС и агроиндикаторами

Проект посвящённый анализу продуктивности сельскохозяйственных угодий на основе данных беспилотных авиационных систем, агроиндикаторов, геоинформационных технологий и средств визуализации решений.

## Структура репозитория

```text
repo_spatiotemporal_bas/
├── README.md
├── app.js
├── spatiotemporal_productivity_analysis.py
├── productivity_observations.csv
```

## Состав проекта

- веб-страница для GitHub Pages;
- демонстрационный адаптивный интерфейс проекта;
- Python-модуль для пространственно-временного анализа;
- пример входных данных по зонам поля и сезонам;
- заготовка под ГИС- и аналитическую визуализацию.


# Аналитический модуль

## Быстрый запуск

```bash
python spatiotemporal_productivity_analysis.py --input productivity_observations.csv --output-dir results
```

## Результаты

Скрипт формирует:

- `scored_observations.csv`
- `zone_season_summary.csv`
- `zone_status.csv`
- `season_summary.csv`
- `gis_layers.json`
- `analysis_report.json`
