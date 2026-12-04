path: ~/projects/docs-gen/docs/ARCHITECTURE.md
descripton:
Слоистая архитектура пакета: cli → models / rendering → execution.
Зависимости направлены строго вниз, циклических связей нет.


----------

```text
cli.py                 точка входа Typer, настройка логгера docs_gen
  |
  +--> models/         домен данных (Pydantic): парсинг docs.yml
  |                      ^ используется
  +--> rendering/      домен генерации Markdown
                         | вызывает
                       execution.py   изоляция subprocess
```

Принцип разделения: `models/` не знает, *как* рисовать таблицу;
`rendering/` не знает, *откуда* берутся данные — они общаются через
контракты Pydantic-моделей. `execution.py` ничего не знает о Markdown.

## Карта модулей

| Модуль | Ответственность | Ключевые символы |
| --- | --- | --- |
| `cli.py` | CLI (Typer), логгер `docs_gen`, вывод результата через rich | `app`, `main()` |
| `models/base.py` | Аргумент команды: flag / value / строка | `CmdArg.parse()` |
| `models/content.py` | Блок контента + валидация по типу | `ContentItem`, `resolved_args` |
| `models/project.py` | Конфиг проекта, документа и оглавления | `DocsConfig.load()`, `ProjectConfig`, `DocItem`, `ReadmeConfig` |
| `rendering/blocks.py` | Чистые генераторы фрагментов MD (без I/O) | `render_markdown_table()`, `render_alert()` |
| `rendering/language.py` | Автоопределение языка по расширению файла | `detect_lang()`, `_EXT_LANG` |
| `rendering/pipeline.py` | Оркестрация: файлы документов + README | `render_item()`, `generate_all()`, `generate_readme()` |
| `execution.py` | subprocess, glob, раскрытие ~, нормализация вывода | `run()` |

Публичный API пакета реэкспортируется из `docs_gen/__init__.py`:
`CmdArg`, `ContentItem`, `DocItem`, `DocsConfig`, `ProjectConfig`,
`generate_all`, `render_item`. Внутри пакетов используются только
относительные импорты (`from ..models import ...`).