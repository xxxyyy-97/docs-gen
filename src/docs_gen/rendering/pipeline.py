"""Оркестрация генерации Markdown."""
from __future__ import annotations

import logging
import shlex
from datetime import datetime
from pathlib import Path

from ..models import DocItem, ProjectConfig, ReadmeConfig
from ..execution import run
from .language import detect_lang
from .blocks import render_markdown_table, render_alert

logger = logging.getLogger(__name__)

def generate_readme(cfg: ProjectConfig, rc: ReadmeConfig) -> str:
    """Генерирует содержимое docs/README.md на основе конфигурации проекта."""
    
    lines: list[str] = []
    
    # 1. Заголовок
    if rc.title:
        lines.append(f"# {rc.title}")
    else:
        lines.append(f"# Документация проекта {cfg.title}")
        
    lines.append("")
    
    # 2. Warning alert (если задан)
    if rc.warning:
        alert_body = rc.warning.strip()
        # Добавляем инструкцию по регенерации
        instruction = (
            f"\n> Чтобы обновить документацию, ознакомьтесь с  [docs-gen](https://github.com/xxxyyy-97/docs-gen), измените исходные файлы или `docs.yml`, "
            f"затем запустите:\n>\n> ```bash\n> uv run docs-gen --config {cfg.docs}/docs.yml\n> ```"
        )
        full_warning = alert_body + instruction
        lines.append(render_alert("CAUTION", full_warning))
        lines.append("")
        
    # 3. Intro text
    if rc.intro:
        lines.append(rc.intro.strip())
        lines.append("")
        
    # 4. Table of Contents
    lines.append("## Содержание")
    lines.append("")
    
    headers_map = {
        "file": "Файл",
        "description": "Описание",
        "order": "Порядок"
    }
    
    selected_cols = rc.columns or ["file", "description"]
    table_headers = [headers_map.get(c, c.capitalize()) for c in selected_cols]
    
    table_rows = []
    for item in cfg.sorted_items:
        row_data = []
        for col in selected_cols:
            if col == "file":
                row_data.append(f"[{item.file}](./{item.file})")
            elif col == "description":
                desc = (item.description or "").strip().replace("\n", " ")
                # Обрезаем длинные описания для таблицы
                if len(desc) > 100:
                    desc = desc[:97] + "..."
                row_data.append(desc)
            elif col == "order":
                row_data.append(str(item.render))
        table_rows.append(row_data)
        
    md_table = render_markdown_table(table_headers, table_rows)
    lines.append(md_table)
    
    # 5. Footer timestamp
    lines.append("")
    lines.append("---")
    lines.append(f"*Последняя генерация: {datetime.now().strftime('%Y-%m-%d %H:%M')}*")
    
    return "\n".join(lines)


def render_item(item: DocItem, cfg: ProjectConfig) -> str:
    base = Path(cfg.path).expanduser()

    header = (
        f"path: {cfg.path}/{cfg.docs}/{item.file}\n"
        f"description:\n{item.description or ''}"
    )

    blocks: list[str] = []

    for c in item.content:
        heading_prefix = "#" * c.title_level

        if c.type == "table":
            # Для таблиц title обязателен или берётся из headers[0] как fallback
            title_text = c.title or (c.headers[0] if c.headers else None)
            logger.debug("Rendering table: %s (level=%d)", title_text, c.title_level)
            md_table = render_markdown_table(c.headers or [], c.rows or [])
            
            if title_text:
                blocks.append(f"{heading_prefix} {title_text}\n\n{md_table}")
            else:
                # Если нет ни title, ни headers — просто таблица без подписи
                blocks.append(md_table)

        elif c.type == "text":
            body_clean = (c.body or "").strip()
            
            if c.title:
                # Есть заголовок → используем его и level
                logger.debug("Rendering text block with title: %s (level=%d)", c.title, c.title_level)
                blocks.append(f"{heading_prefix} {c.title}\n\n{body_clean}")
            else:
                # Нет заголовка → чистый текст, никаких ## / ###
                logger.debug("Rendering plain text block (%d chars)", len(body_clean))
                blocks.append(body_clean)

        elif c.type == "alert":
            logger.debug("Rendering alert [%s]", c.alert)
            alert_md = render_alert(c.alert, c.body or "")
            
            if c.title:
                blocks.append(f"{heading_prefix} {c.title}\n\n{alert_md}")
            else:
                blocks.append(alert_md)

        elif c.type == "command":
            if not c.cmd:
                logger.warning("Skipping command block without 'cmd' field")
                continue

            # Команда всегда имеет заголовок: явный title или сама команда как fallback
            title_text = c.title or shlex.join([c.cmd, *c.resolved_args])
            prompt = shlex.join([c.cmd, *c.resolved_args])

            logger.debug("Executing command: %s (level=%d)", prompt, c.title_level)
            try:
                output = run(c.cmd, c.resolved_args, cwd=base)
                logger.debug("Command succeeded (%d chars)", len(output))
            except RuntimeError as e:
                output = f"ОШИБКА ВЫПОЛНЕНИЯ КОМАНДЫ: {e}"
                logger.error("Command failed: %s", e)

            # Язык вывода: явный lang из YAML, иначе авто по расширению
            out_lang = c.lang
            if out_lang == "bash" and c.cmd == "cat":
                out_lang = detect_lang(c.resolved_args, default=c.lang)

            # ДВА блока: команда (bash) + вывод (lang)
            blocks.append(
                f"{heading_prefix} {title_text}\n\n"
                f"```bash\n{prompt}\n```\n"
                f"```{out_lang}\n{output.rstrip()}\n```"
            )

    return "\n\n".join([header, "-"*10, *blocks])


def generate_all(cfg: ProjectConfig) -> list[Path]:
    out_dir = Path(cfg.path).expanduser() / cfg.docs
    out_dir.mkdir(parents=True, exist_ok=True)
    created: list[Path] = []

    for item in cfg.sorted_items:
        logger.info("Generating file: %s (render=%d)", item.file, item.render)

        content = render_item(item, cfg)
        target = out_dir / item.file
        target.write_text(content, encoding="utf-8")
        created.append(target)

    # ГЕНЕРАЦИЯ README.MD (если настроено)
    if cfg.readme:
        logger.info("Generating index file: README.md")
        readme_content = generate_readme(cfg, cfg.readme)
        readme_path = out_dir / "README.md"
        readme_path.write_text(readme_content, encoding="utf-8")
        created.append(readme_path)

    return created
