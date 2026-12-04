path: ~/projects/docs-gen/docs/CLI.md
descripton:
Точка входа Typer и настройка логирования.


----------

## Реализация CLI

```bash
cat src/docs_gen/cli.py
```
```python
"""CLI: docs-gen --config docs.yml"""
from __future__ import annotations
import logging
import sys
from pathlib import Path

import typer
from rich.console import Console

from .models import DocsConfig, ProjectConfig
from .rendering import generate_all

app = typer.Typer()
console = Console()


@app.command()
def main(
    config: Path = typer.Option("docs.yml", "--config", "-c", help="Путь к docs.yml"),
    verbose: bool = typer.Option(False, "--verbose", "-v", help="Подробный вывод команд"),
):
    """Генерация markdown-документации из docs.yml."""
    # 1. Получаем логгер нашего пакета
    logger = logging.getLogger("docs_gen")
    
    # 2. Устанавливаем уровень глобально для этого пакета
    if verbose:
        logger.setLevel(logging.DEBUG)
    else:
        logger.setLevel(logging.INFO) # Или INFO, если хотите видеть ошибки
        
    # 3. Настраиваем форматирование ТОЛЬКО если еще нет обработчиков
    # (чтобы не дублировать логи при повторных вызовах или тестах)
    if not logger.handlers:
        handler = logging.StreamHandler(sys.stderr)
        formatter = logging.Formatter("%(asctime)s [%(levelname)-5s] %(name)s: %(message)s", datefmt="%H:%M:%S")
        handler.setFormatter(formatter)
        logger.addHandler(handler)
        
    # Отключаем propagate, чтобы сообщения не дублировались в root logger
    logger.propagate = False
    
    cfg = DocsConfig.load(config)
    if cfg.project is None:
        raise ValueError("В docs.yml отсутствует секция 'project'")
    proj = ProjectConfig(**cfg.project)
    files = generate_all(proj)
    for f in files:
        console.print(f"  [green]✓[/green] {f}")
    console.print(f"\n[bold]{len(files)} файлов создано.[/bold]")


if __name__ == "__main__":
    app()
```

Логгер настраивается на корень дерева `docs_gen` — все модули
(`docs_gen.rendering.pipeline` и т.д.) наследуют уровень и handler.
`-v` включает DEBUG, без флага — WARNING. `propagate=False` защищает
от дублей через root-логгер. Handler создаётся один раз (защита при
повторных вызовах и в тестах).

## Метаданные пакета и зависимости

```bash
cat pyproject.toml
```
```toml
[project]
name = "docs-gen"
version = "0.1.0"
description = "Генератор markdown-документации из декларативного docs.yml"
readme = "README.md"
license = "MIT"
license-files = ["LICENSE"]
authors = [
    { name = "xxxyyy-97", email = "102466004+xxxyyy-97@users.noreply.github.com" }
]
requires-python = ">=3.14"
dependencies = [
    "ruamel-yaml>=0.18",
    "pydantic>=2.0",
    "jinja2>=3.1",
    "typer>=0.15",
]

[project.scripts]
docs-gen = "docs_gen.cli:app"

[project.urls]
Homepage = "https://github.com/xxxyyy-97/docs-gen"
Repository = "https://github.com/xxxyyy-97/docs-gen"

[build-system]
requires = ["uv_build>=0.12.24,<0.13.0"]
build-backend = "uv_build"

[tool.uv]
package = true

[tool.pyright]
venvPath = "."
venv = ".venv"
pythonVersion = "3.14"

[dependency-groups]
dev = [
    "pytest>=9.2.0",
]
```