"""Пакет алгоритмической обработки числовых рядов.

Публичный API пакета:

Генерация ряда:
    random_series, sine_series, trend_series

Статистика:
    mean, median, spread, summarize

Скользящие средние:
    simple_moving_average,
    centered_moving_average,
    exponential_moving_average """

from .generator import random_series, sine_series, trend_series
from .stats import mean, median, spread, summarize
from .moving_average import (
    simple_moving_average,
    centered_moving_average,
    exponential_moving_average,
    simple_moving_average_deque,
    benchmark_moving_average,
)
from .deque_average import (
    simple_moving_average_deque,
    centered_moving_average_deque,
    exponential_moving_average_deque,
)
from .io_json import save_series_json, load_series_json
from .io_file import load_series_txt, load_series_csv

__all__ = [
    # генерация
    "random_series", "sine_series", "trend_series",
    # статистика
    "mean", "median", "spread", "summarize",
    # скользящие средние (list)
    "simple_moving_average",
    "centered_moving_average",
    "exponential_moving_average",
    "simple_moving_average_deque",
    "benchmark_moving_average",
    # скользящие средние (deque)
    "simple_moving_average_deque",
    "centered_moving_average_deque",
    "exponential_moving_average_deque",
    # ввод/вывод
    "save_series_json", "load_series_json",
    "load_series_txt", "load_series_csv",
]

__version__ = "1.0.0"