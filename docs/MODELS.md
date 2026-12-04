path: ~/projects/docs-gen/docs/MODELS.md
descripton:
Pydantic-модели: валидация docs.yml происходит до начала генерации.
Ошибка в конфиге → ValidationError с указанием проблемного поля.


----------

## CmdArg — аргумент команды

```bash
cat src/docs_gen/models/base.py
```
```python
from __future__ import annotations
from typing import Any
from pydantic import BaseModel


class CmdArg(BaseModel):
    flag: str | None = None
    value: str | None = None

    @classmethod
    def parse(cls, raw: Any) -> "CmdArg":
        if isinstance(raw, str):
            return cls(value=raw)
        return cls(**raw)
```

Строка в YAML (`args: file.txt`) превращается в `CmdArg(value=...)`,
словарь `{flag: I, value: '...'}` — в оба поля. Свойство
`ContentItem.resolved_args` собирает плоский список `['-I', '...']`.

## ContentItem — блок контента

```bash
cat src/docs_gen/models/content.py
```
```python
from pydantic import BaseModel, Field, model_validator
from typing import Any, Literal
from .base import CmdArg

class ContentItem(BaseModel):
    """
    Элемент контента: command | table | text | alert.

    Примеры YAML:
      # Команда
      - cmd: cat
        args: file.txt

      # Таблица
      - type: table
        headers: ["Name", "Port"]
        rows: [["pg_dwh", "5432"]]

      # Текст
      - type: text
        title: Примечание
        body: ...

      # Алерт
      - type: alert
        alert: WARNING
        title: Не редактируйте вручную
        body: Файл генерируется автоматически.
    """

    # ── Поле типа ──
    type: Literal["command", "table", "text", "alert"] = "command"

    # ── Для команд ──
    cmd: str | None = None
    args: list[Any] | str = []

    # ── Общие поля ──
    title: str | None = None
    title_level: int = Field(default=2, ge=1, le=6)

    # ── Для таблиц ──
    headers: list[str] | None = None
    rows: list[list[str]] | None = None

    # ── Для текста и алертов ──
    body: str | None = None

    # ── НОВОЕ: вид алерта ──
    alert: Literal["NOTE", "TIP", "IMPORTANT", "WARNING", "CAUTION"] = "NOTE"

    # ── НОВОЕ: язык блока вывода команды ──
    # bash | yaml | sql | json | toml | python | dockerfile | text | ...
    lang: str = "bash"

    @model_validator(mode="after")
    def validate_content_type(self) -> "ContentItem":
        """Проверяет корректность заполнения полей в зависимости от типа."""

        if self.type == "command":
            if not self.cmd:
                raise ValueError("Поле 'cmd' обязательно для type='command'")

        elif self.type == "table":
            if self.headers is None or self.rows is None:
                raise ValueError("Поля 'headers' и 'rows' обязательны для type='table'")
            if len(self.headers) == 0:
                raise ValueError("'headers' не может быть пустым списком")

            expected_cols = len(self.headers)
            for i, row in enumerate(self.rows):
                if len(row) != expected_cols:
                    raise ValueError(
                        f"Строка {i} имеет {len(row)} колонок, ожидалось {expected_cols}"
                    )

        elif self.type in ("text", "alert"):
            if self.body is None:
                raise ValueError(f"Поле 'body' обязательно для type='{self.type}'")

        return self

    @property
    def resolved_args(self) -> list[str]:
        """Разрешает аргументы команды в плоский список строк."""
        if self.type != "command" or not self.cmd:
            return []

        raw = [self.args] if isinstance(self.args, str) else self.args
        out: list[str] = []
        for a in raw:
            arg = CmdArg.parse(a)
            if arg.flag is not None:
                out.append(f"-{arg.flag}")
            if arg.value is not None:
                out.append(arg.value)
        return out
```

## Правила валидации по типам

| type | Обязательные поля | Проверки |
| --- | --- | --- |
| command | cmd | cmd непустой |
| table | headers, rows | headers непустой; длина каждой строки == числу колонок |
| text | body | body задан |
| alert | body | body задан; alert ∈ NOTE/TIP/IMPORTANT/WARNING/CAUTION (Literal) |

## Конфигурация проекта и оглавления

```bash
cat src/docs_gen/models/project.py
```
```python
"""Конфигурация проекта: DocsConfig, ProjectConfig, DocItem."""
from __future__ import annotations
from pathlib import Path
from typing import Any
from pydantic import BaseModel, Field
from ruamel.yaml import YAML
from .content import ContentItem

class ReadmeConfig(BaseModel):
    """Настройки автогенерации docs/README.md."""
    
    # Заголовок H1 в начале файла
    title: str | None = None
    
    # Текст-вступление под заголовком (Markdown)
    intro: str | None = None
    
    # Предупреждение о том, что файлы генерируются автоматически
    warning: str | None = "Этот каталог генерируется автоматически утилитой docs-gen."
    
    # Колонки для таблицы оглавления. 
    # Доступные значения: 'file', 'description', 'order'
    columns: list[str] = ["file", "description"]

class DocItem(BaseModel):
    item: str
    render: int
    file: str
    description: str | None = None
    content: list[ContentItem] = []


class DocsConfig(BaseModel):
    version: str | None = None
    project: dict[str, Any] | None = None

    @classmethod
    def load(cls, path: Path | str) -> "DocsConfig":
        yaml = YAML()
        with open(path) as f:
            data = yaml.load(f)
        return cls(**data)


class ProjectConfig(BaseModel):
    title: str
    path: str
    docs: str
    items: list[DocItem] = Field(default_factory=list)
    readme: ReadmeConfig | None = None

    @property
    def sorted_items(self) -> list[DocItem]:
        return sorted(self.items, key=lambda i: i.render)
```

`DocsConfig.load()` читает YAML через ruamel.yaml.
`ProjectConfig.sorted_items` сортирует документы по `render` —
это позволяет ссылаться в description на файлы, которые будут
созданы позже. `ReadmeConfig` управляет генерацией `docs/README.md`.