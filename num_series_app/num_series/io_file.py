"""Чтение числовых рядов из простых текстовых файлов.

Поддерживаемые форматы:
    .txt — по одному числу на строку (пустые строки и #-комментарии пропускаются).
    .csv — числа через запятую / точку с запятой / пробел / табуляцию
           (первая строка, начинающаяся с "value" или "x", считается заголовком)
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import List, Union

PathLike = Union[str, Path]
_SEPARATORS = re.compile(r"[;,\s]+")


def load_series_txt(path: PathLike) -> List[float]:
    """Читает числа из .txt — по одному на строку."""
    file_path = Path(path)

    if not file_path.exists():
        raise ValueError(f"Файл не найден: {file_path}")

    result: List[float] = []
    try:
        with file_path.open("r", encoding="utf-8") as f:
            for lineno, raw in enumerate(f, start=1):
                line = raw.strip()
                if not line or line.startswith("#"):
                    continue

                try:
                    result.append(float(line))
                except ValueError as err:
                    raise ValueError(
                        f"Ошибка в файле {file_path}:{lineno}: "
                        f"'{line}' не является числом"
                    ) from err
    except OSError as err:
        raise ValueError(f"Не удалось прочитать файл {file_path}: {err}") from err

    if not result:
        raise ValueError(f"Файл {file_path} не содержит чисел")

    return result


def load_series_csv(path: PathLike) -> List[float]:
    """Читает числа из .csv — через разделитель, возможно, с заголовком."""
    file_path = Path(path)

    if not file_path.exists():
        raise ValueError(f"Файл не найден: {file_path}")

    result: List[float] = []
    try:
        with file_path.open("r", encoding="utf-8") as f:
            for lineno, raw in enumerate(f, start=1):
                line = raw.strip()
                if not line or line.startswith("#"):
                    continue

                # Пропускаем заголовок в первой строке
                if lineno == 1 and (line.lower().startswith("value") or line.lower().startswith("x")):
                    continue

                # Разбиваем строку по разделителям
                parts = _SEPARATORS.split(line)
                for part in parts:
                    if not part:
                        continue
                    try:
                        result.append(float(part))
                    except ValueError as err:
                        raise ValueError(
                            f"Ошибка в файле {file_path}, строка {lineno}: "
                            f"'{part}' не является числом"
                        ) from err
    except OSError as err:
        raise ValueError(f"Не удалось прочитать файл {file_path}: {err}") from err

    if not result:
        raise ValueError(f"Файл {file_path} не содержит чисел")

    return result

def load_series_auto(path: PathLike) -> List[float]:
    """Автоматически определяет формат файла по расширению."""
    p = Path(path)
    ext = p.suffix.lower()
    if ext == ".json":
        # Импортируем здесь, чтобы избежать циклического импорта
        from .io_json import load_series_json
        return load_series_json(p)
    elif ext == ".txt":
        return load_series_txt(p)
    elif ext in (".csv", ".tsv"):
        return load_series_csv(p)
    else:
        raise ValueError(f"Неподдерживаемый формат файла: {ext}")