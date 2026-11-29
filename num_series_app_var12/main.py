"""Точка входа: демонстрация модульного приложения (Вариант 12)."""
from __future__ import annotations

import argparse
import sys
import json
import csv
import math
from pathlib import Path
from typing import List

from num_series import (
    # Генерация
    random_series,
    # Статистика
    summarize,
    # Скользящие средние (list)
    simple_moving_average,
    exponential_moving_average,
    # Скользящие средние (deque)
    simple_moving_average_deque,
    exponential_moving_average_deque,
    # Бенчмарк
    benchmark_moving_average,
    # I/O
    load_series_json, load_series_txt, load_series_csv
)

def build_variant12_series(n: int, seed: int) -> List[float]:
    """500 чисел из равномерного распределения [0, 100) (по варианту 1)."""
    return random_series(n, low=0.0, high=100.0, seed=seed)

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

def calculate_rmse(original: List[float], smoothed: List[float], window: int) -> float:
    """Расчёт СКО (RMSE) между исходным рядом (в зоне i >= k-1) и сглаженным."""
    orig_zone = original[window-1:]
    squared_diffs = [(o - s) ** 2 for o, s in zip(orig_zone, smoothed)]
    if not squared_diffs:
        return 0.0
    return math.sqrt(sum(squared_diffs) / len(squared_diffs))

def print_series(title: str, values: List[float], fmt: str = "{:>8.2f}") -> None:
    print(f"\n{title} (длина={len(values)}):")
    if len(values) > 20:
        first_part = " ".join(fmt.format(v) for v in values[:10])
        last_part = " ".join(fmt.format(v) for v in values[-10:])
        print(f" {first_part} ... {last_part}")
    else:
        print(" " + " ".join(fmt.format(v) for v in values))

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Обработка числовых рядов (Вариант 12)",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument("--n", type=int, default=500, help="количество точек в ряде")
    parser.add_argument("--window", type=int, nargs="+", default=[5, 10, 20],
                        help="одно или несколько окон для СА (через пробел)")
    parser.add_argument("--alpha", type=float, default=0.3, help="коэффициент сглаживания для EMA")
    parser.add_argument("--seed", type=int, default=42, help="зерно ГПСЧ")
    
    parser.add_argument("--input", metavar="FILE", help="читать ряд из файла (.json, .txt, .csv)")
    parser.add_argument("--export", metavar="FILE", help="экспорт исходного ряда в CSV")
    parser.add_argument("--json", action="store_true", help="вывести результат в формате JSON")
    
    parser.add_argument("--benchmark", action="store_true",
                        help="замерить время выполнения SMA для list и deque")

    parser.add_argument("--save", metavar="FILE", help="сохранить ряд в JSON")
    parser.add_argument("--load", metavar="FILE", help="загрузить ряд из файла")
    
    return parser

def main(argv: List[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    try:
        # Получаем данные
        input_file = args.load or args.input
        if input_file:
            data = load_data_from_file(input_file)
            source_title = f"Файл: {input_file}"
        else:
            data = build_variant12_series(args.n, args.seed)
            source_title = "Ряд: uniform[0, 100) (Вариант 12)"

        # Статистика
        stats = summarize(data)

        # Фильтрация окон (Краевой кейс из Вар. 12)
        valid_windows = []
        for w in args.window:
            if w <= 0 or w > len(data):
                print(f"Предупреждение: окно {w} недопустимо (1 <= k <= {len(data)}). Пропущено.", file=sys.stderr)
            else:
                valid_windows.append(w)

        if not valid_windows:
            print("Ошибка: не передано ни одного валидного окна.", file=sys.stderr)
            return 1

        # Экспорт в CSV
        if args.export:
            with open(args.export, "w", newline="", encoding="utf-8") as f:
                w = csv.writer(f)
                w.writerow(["i", "value"])
                for i, v in enumerate(data):
                    w.writerow([i, v])
            print(f"Экспортировано в {args.export}")

        # Расчёт для каждого валидного окна
        best_window = None
        min_rmse = float('inf')
        window_results = {}

        for w in valid_windows:
            sma_list = simple_moving_average(data, w)
            sma_deque = simple_moving_average_deque(data, w)
            ema = exponential_moving_average_deque(data, args.alpha)
            
            rmse = calculate_rmse(data, sma_list, w)
            window_results[w] = {
                "sma_list": sma_list,
                "sma_deque": sma_deque,
                "ema": ema,
                "rmse": rmse
            }
            
            if rmse < min_rmse:
                min_rmse = rmse
                best_window = w

        # Вывод в формате JSON
        if args.json:
            output = {
                "data": data,
                "stats": stats,
                "best_window": best_window,
                "results": {str(w): res["rmse"] for w, res in window_results.items()}
            }
            print(json.dumps(output, indent=2))
            return 0

        # Обычный текстовый вывод
        print("=" * 60)
        print(source_title)
        print("-" * 60)
        print(f"Среднее арифметическое : {stats['mean']:>10.4f}")
        print(f"Медиана : {stats['median']:>10.4f}")
        print(f"Размах (max - min) : {stats['spread']:>10.4f}")
        print(f"min / max : {stats['min']:>10.4f} / {stats['max']:>4f}")

        print_series("Исходный ряд", data)

        for w in valid_windows:
            res = window_results[w]
            print(f"\n{'-' * 60}")
            print(f"Окно k = {w} (СКО: {res['rmse']:.4f})")
            print_series(f"SMA (list), k={w}", res["sma_list"])
            print_series(f"SMA (deque), k={w}", res["sma_deque"])
            print_series(f"EMA (deque), alpha={args.alpha}", res["ema"])

        print(f"\n{'=' * 60}")
        print(f"ЛУЧШЕЕ ОКНО: k = {best_window} (минимальное СКО = {min_rmse:.4f})")
        
        # --- Бенчмарк ---
        if args.benchmark:
            print("-" * 60)
            print(f"Замер времени выполнения SMA (среднее за 1000 повторов) для окна k={best_window}:")
            # Замеряем для лучшего окна, чтобы не замерять для каждого
            timings = benchmark_moving_average(data, best_window, repeats=1000)
            print(f" list : {timings['list']:.8f} c")
            print(f" deque : {timings['deque']:.8f} c")
            print(f" отношение (list/deque): {timings['list']/timings['deque']:.2f}")
            
        print("=" * 60)

    except ValueError as err:
        print(f"Ошибка: {err}", file=sys.stderr)
        return 1

    return 0

if __name__ == "__main__":
    raise SystemExit(main())