path: ~/projects/docs-gen/docs/PROJECT_TREE.md
descripton:
Актуальная структура репозитория docs-gen.


----------

## Дерево файлов

```bash
tree -a -I '.venv|.git|__pycache__|.pytest_cache'
```
```text
.
├── .gitignore
├── .python-version
├── LICENSE
├── README.md
├── docs
│   ├── ARCHITECTURE.md
│   ├── CLI.md
│   ├── EXECUTION.md
│   ├── MODELS.md
│   ├── PROJECT_TREE.md
│   ├── README.md
│   ├── RENDERING.md
│   ├── TESTS.md
│   └── docs.yml
├── pyproject.toml
├── src
│   └── docs_gen
│       ├── __init__.py
│       ├── cli.py
│       ├── execution.py
│       ├── models
│       │   ├── __init__.py
│       │   ├── base.py
│       │   ├── content.py
│       │   └── project.py
│       └── rendering
│           ├── __init__.py
│           ├── blocks.py
│           ├── language.py
│           └── pipeline.py
├── test
│   ├── __init__.py
│   └── test_config.py
└── uv.lock

7 directories, 28 files
```

Из листинга исключены служебные каталоги (.venv, .git, кэши).
Каталог `docs/` содержит результат работы этого же генератора.