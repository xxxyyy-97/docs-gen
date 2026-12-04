# docs-gen

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python](https://img.shields.io/badge/python-%E2%89%A53.14-blue)](pyproject.toml)

Генератор markdown-документации из декларативного `docs.yml`.

**Проблема:** документация для LLM-агентов устаревает быстрее, чем её успевают
править руками. Конфиги изменились — а в контексте агента лежит снапшот
месячной давности.

**Решение:** описываете документы один раз в YAML — генератор собирает их из
актуальных исходников при каждом запуске. Файлы, структура дерева, конфиги
всегда свежие; руками пишется только нарратив.

```
docs.yml  ──►  docs-gen  ──►  docs/*.md + оглавление
   │                            │
   └── что dokumentировать      └── готовый контекст для LLM
```

## Возможности

- **Четыре типа блоков**: `command` (вывод shell-команд), `table`, `text`, `alert` (GitHub-style `> [!WARNING]`)
- **Разделение команды и вывода**: команда в `bash`, вывод — отдельным блоком с подсветкой
- **Автоопределение языка** по расширению файла: `.yml → yaml`, `.sql → sql`, `Dockerfile* → dockerfile`…
- **Оглавление**: `docs/README.md` с таблицей документов и caution-алертом о регенерации
- **Валидация до генерации**: Pydantic ловит ошибки конфига с указанием поля
- **Устойчивость**: упавшая команда не прерывает генерацию — ошибка попадает в документ

> [!WARNING]
> Команды из `docs.yml` выполняются через shell (`shell=True`, таймаут 60 с).
> Конфиг — доверенный код: не запускайте чужие `docs.yml` без ревью.

## Требования

- **Python ≥ 3.14** (проект использует свежий синтаксис типов)
- [uv](https://docs.astral.sh/uv/) для установки
- Unix-окружение (команды `cat`, `tree`, `awk` — то, что укажете в конфиге)

## Установка

```bash
# В проект, который хотите документировать:
uv add git+https://github.com/xxxyyy-97/docs-gen

# Для разработки самого генератора (editable):
git clone https://github.com/xxxyyy-97/docs-gen
cd docs-gen && uv sync
```

## Быстрый старт

1. В корне **вашего** проекта создайте `docs/docs.yml`:

```yaml
version: "1.0"
project:
  title: Мой проект
  path: ~/projects/my-app        # корень проекта; поддерживает ~
  docs: docs                     # куда писать .md

  readme:                        # опционально: оглавление docs/README.md
    intro: Технический контекст проекта для LLM-анализа.
    columns: [file, description]

  items:
    - item: config
      render: 10                 # порядок генерации (по возрастанию)
      file: CONFIGURATION.md
      description: Конфигурация приложения.
      content:
        - cmd: cat               # type: command по умолчанию
          args: pyproject.toml   # язык вывода определится как toml
          title: Зависимости

        - type: table
          title: Сервисы
          headers: ["Name", "Port"]
          rows:
            - ["PostgreSQL", "5432"]

        - type: alert
          alert: WARNING
          body: Не редактируйте этот файл вручную!

        - type: text             # без title — просто текст под блоком
          body: Порт 5432 проброшен на хост для доступа из WSL.

    - item: structure
      render: 99
      file: PROJECT_TREE.md
      description: Структура проекта.
      content:
        - cmd: tree
          args:
            - flag: a
            - flag: I
              value: '.venv|.git|node_modules'
          title: Дерево файлов
          lang: text
```

2. Запустите из корня своего проекта:

```bash
uv run docs-gen --config docs/docs.yml
```

Результат: `docs/CONFIGURATION.md`, `docs/PROJECT_TREE.md` и `docs/README.md`
(оглавление) — готовые к скармливанию LLM. Перегенерация после любых изменений
в проекте — та же команда.

## Формат `docs.yml`

### Секция `project`

| Поле | Тип | Обязательное | Описание |
|------|-----|--------------|----------|
| `title` | string | Да | Название проекта |
| `path` | string | Да | Корень проекта; поддерживает `~` |
| `docs` | string | Да | Поддиректория для вывода `.md` |
| `items` | list | Нет | Документы для генерации |
| `readme` | object | Нет | Настройки оглавления `docs/README.md` |

### Секция `readme`

| Поле | Тип | По умолчанию | Описание |
|------|-----|--------------|----------|
| `title` | string | `Документация проекта {title}` | Заголовок H1 |
| `intro` | string | — | Вступление (Markdown) |
| `warning` | string | текст о генерации | Тело `[!CAUTION]`; пустая строка — блок скрыт |
| `columns` | list | `[file, description]` | Колонки оглавления: `file`, `description`, `order` |

### Элемент `items[]`

| Поле | Тип | Обязательное | Описание |
|------|-----|--------------|----------|
| `item` | string | Да | Идентификатор |
| `render` | int | Да | Порядок генерации (по возрастанию) |
| `file` | string | Да | Имя выходного файла |
| `description` | string | Нет | Шапка документа; используйте `\|` для многострочности |
| `content` | list | Нет | Блоки контента |

### Блоки `content[]`

Общие поля: `type` (default `command`), `title`, `title_level` (1–6, default 2).

**`command`** — выполнение команды, два code-блока (команда + вывод):

| Поле | Обязательное | Описание |
|------|--------------|----------|
| `cmd` | Да | `cat`, `tree`, `awk`, любая утилита |
| `args` | Нет | Строка, список строк или `{flag, value}` |
| `lang` | Нет | Язык вывода (default `bash`); для `cat` определяется автоматически |

Без `title` заголовком становится сама команда. Форматы `args`:

```yaml
args: docker-compose.yml        # строка
args: [file1.yml, file2.yml]    # список
args:                           # флаги
  - flag: a                     # → -a
  - flag: I
    value: 'venv|.git'          # → -I venv|.git
```

Автоязык (только `cat` + дефолтный `lang`): `.yml/.yaml→yaml`, `.json→json`,
`.toml→toml`, `.sql→sql`, `.py→python`, `.sh→bash`, `Dockerfile*→dockerfile`.
Явный `lang` всегда побеждает.

**`table`** — Markdown-таблица: `headers` (обяз.), `rows` (обяз., длина строки =
числу колонок). Без `title` подписью становится первый заголовок колонки.

**`text`** — произвольный Markdown: `body` (обяз.). Без `title` вставляется
без заголовка — удобно для пояснений после команд. Списки, ссылки, форматирование
работают как есть.

**`alert`** — GitHub-style врезка: `alert` ∈ `NOTE|TIP|IMPORTANT|WARNING|CAUTION`
(default `NOTE`), `body` (обяз.). Рендерится как `> [!KIND]`; `title` опционален.

## CLI

```bash
docs-gen [--config PATH] [--verbose]
```

| Флаг | Короткий | Описание |
|------|----------|----------|
| `--config` | `-c` | Путь к `docs.yml` (default `docs.yml`) |
| `--verbose` | `-v` | DEBUG-логи в stderr |

### Поведение при ошибках

- **Упавшая команда** → сообщение `ОШИБКА ВЫПОЛНЕНИЯ КОМАНДЫ` в блоке вывода, генерация продолжается
- **Пустой `content`** → файл только с шапкой
- **Некорректный YAML** → `ValidationError` до начала генерации, с указанием поля

## Использование как Python-библиотеки

```python
from pathlib import Path
from docs_gen.models import DocsConfig, ProjectConfig
from docs_gen.rendering import generate_all

cfg = DocsConfig.load(Path("docs/docs.yml"))
proj = ProjectConfig(**cfg.project)
files = generate_all(proj)
```

## Документация самого генератора

Проект документирует себя тем же инструментом (dogfooding):
**[docs/README.md](docs/README.md)** — архитектура, модели, рендеринг,
выполнение команд, тесты. Конфиг: [docs/docs.yml](docs/docs.yml).

Разработка:

```bash
git clone https://github.com/xxxyyy-97/docs-gen
cd docs-gen
uv sync
uv run pytest -q                          # тесты
uv run docs-gen --config docs/docs.yml    # перегенерация своей документации
```

## Лицензия

MIT
