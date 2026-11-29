"""Точка входа: демонстрация модульного приложения обработки числовых рядов."""
from __future__ import annotations

import argparse
import sys
import json
import csv
from pathlib import Path
from typing import List

from num_series import (
    # Генерация
    random_series, sine_series, trend_series,
    # Статистика
    summarize,
    # Скользящие средние (list)
    simple_moving_average, centered_moving_average, exponential_moving_average,
    # Бенчмарк и deque
    simple_moving_average_deque, benchmark_moving_average,
    # I/O
    load_series_json, load_series_txt, load_series_csv, save_series_json
)

# ---
# Фабрика ряда
# ---
def build_series(kind: str, n: int, seed: int) -> List[float]:
    if kind == "random":
        return random_series(n, low=-50, high=50, seed=seed)
    if kind == "sine":
        return sine_series(n, amplitude=10, frequency=2, noise=1.5, seed=seed)
    if kind == "trend":
        return trend_series(n, start=0, step=1.0, noise=0.5, seed=seed)
    raise ValueError(f"Неизвестный тип ряда: {kind!r}")

# ---
# загрузка данных из файла (автоопределение формата)
# ---
def load_data_from_file(filepath: str) -> List[float]:
    path = Path(filepath)
    ext = path.suffix.lower()
    if ext == ".json":
        return load_series_json(path)
    elif ext == ".txt":
        return load_series_txt(path)
    elif ext in (".csv", ".tsv"):
        return load_series_csv(path)
    else:
        raise ValueError(f"Неподдерживаемый формат файла: {ext}")

# ---
# Печать
# ---
def print_series(title: str, values: List[float], fmt: str = "{:>10.3f}") -> None:
    print(f"\n{title} (n={len(values)}):")
    print(" " + " ".join(fmt.format(v) for v in values))

def print_header(kind: str, n: int) -> None:
    print("=" * 60)
    print(f"Тип ряда: {kind}, n = {n}")
    print("-" * 60)

def print_stats(stats: dict) -> None:
    print(f"Среднее арифметическое : {stats['mean']:>10.4f}")
    print(f"Медиана                : {stats['median']:>10.4f}")
    print(f"Размах (max - min)     : {stats['spread']:>10.4f}")
    print(f"min / max              : {stats['min']:>10.4f} / {stats['max']:>4f}")

def print_footer() -> None:
    print("=" * 60)

# ---
# Разбор аргументов
# ---
def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Алгоритмическая обработка числовых рядов",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument("--kind", choices=["random", "sine", "trend"], default="sine",
                        help="тип генерируемого ряда")
    parser.add_argument("--n", type=int, default=20, help="количество точек в ряде")
    parser.add_argument("--window", type=int, default=3, help="размер окна для скользящей средней")
    parser.add_argument("--alpha", type=float, default=0.3, help="коэффициент сглаживания для EMA")
    parser.add_argument("--seed", type=int, default=42, help="зерно ГПСЧ для воспроизводимости")
    parser.add_argument("--input", metavar="FILE", help="читать ряд из файла (.json, .txt, .csv) вместо генерации")
    parser.add_argument("--export", metavar="FILE", help="экспорт исходного ряда в CSV")
    parser.add_argument("--json", action="store_true", help="вывести результат в формате JSON")
    parser.add_argument("--benchmark", action="store_true",
                        help="замерить время выполнения SMA для list и deque")
    parser.add_argument("--save", metavar="FILE", help="сохранить ряд в JSON")
    parser.add_argument("--load", metavar="FILE", help="загрузить ряд из файла")
    
    return parser

# ---
# main
# ---
def main(argv: List[str] | None = None) -> int:
    """Точка входа. Возвращает код выхода (0 — успех, 1 — ошибка)."""
    args = build_parser().parse_args(argv)

    try:
        # Чтение или генерация
        input_file = args.load or args.input
        if input_file:
            data = load_data_from_file(input_file)
            source_title = f"Файл: {input_file}"
        else:
            data = build_series(args.kind, args.n, args.seed)
            source_title = f"Тип ряда: {args.kind}"

        # Расчёты
        stats = summarize(data)
        sma = simple_moving_average(data, args.window)
        ema = exponential_moving_average(data, args.alpha)
        
        cma = (
            centered_moving_average(data, args.window)
            if args.window % 2 == 1 else None
        )

        # Экспорт CSV
        if args.export:
            with open(args.export, "w", newline="", encoding="utf-8") as f:
                w = csv.writer(f)
                w.writerow(["i", "value"])
                for i, v in enumerate(data):
                    w.writerow([i, v])
            print(f"Экспортировано в {args.export}")
        if args.save:
            save_series_json(data, args.save)
            print(f"сохранено в JSON: {args.save}")
        # Экспорт JSON
        if args.json:
            print(json.dumps({"data": data, "stats": stats, "sma": sma, "ema": ema}, indent=2))
            return 0

    except ValueError as err:
        print(f"Ошибка: {err}", file=sys.stderr)
        return 1

    # Текстовый вывод
    print_header(source_title, len(data))
    print_stats(stats)

    print_series("Исходный ряд", data)
    print_series(f"SMA (window={args.window})", sma)
    print_series(f"EMA (alpha={args.alpha})", ema)
    if cma is not None:
        print_series(f"Центрированное MA (window={args.window})", cma)

    # Бенчмарк
    if args.benchmark:
        print("-" * 60)
        print("Замер времени выполнения SMA (среднее за 1000 повторов):")
        timings = benchmark_moving_average(data, args.window, repeats=1000)
        print(f" list : {timings['list']:.8f} c")
        print(f" deque : {timings['deque']:.8f} c")
        print(f" отношение (list/deque): {timings['list']/timings['deque']:.2f}")

    print_footer()
    return 0

if __name__ == "__main__":
    raise SystemExit(main())