"""Специфичные тесты для Варианта 12 (в соответствии с п.5 методички)."""
import random
import math
import pytest
import subprocess
import sys
from pathlib import Path

# Импорты из твоего проекта
from num_series.generator import random_series
from num_series.moving_average import simple_moving_average, exponential_moving_average
from num_series.deque_average import simple_moving_average_deque

ROOT = Path(__file__).resolve().parent.parent
MAIN = ROOT / "main.py"

# Вспомогательная функция для CLI
def run_cli(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(MAIN), *args],
        capture_output=True, text=True, cwd=ROOT, timeout=30
    )

# ==========================================
# 1. Генератор ряда (Вариант 1: uniform [0, 100))
# ==========================================
class TestVariant12Generator:
    def test_length_and_type(self):
        data = random_series(500, low=0.0, high=100.0, seed=42)
        assert len(data) == 500
        assert all(isinstance(x, float) for x in data)

    def test_bounds_and_reproducibility(self):
        data = random_series(500, low=0.0, high=100.0, seed=42)
        data2 = random_series(500, low=0.0, high=100.0, seed=42)
        assert all(0 <= x < 100 for x in data)
        assert data == data2

# ==========================================
# 2. Доп. показатель: поиск лучшего окна по СКО (RMSE)
# ==========================================
def calculate_rmse(original, smoothed, window):
    """Ручной расчет СКО (дублируем логику из main.py для теста)."""
    orig_zone = original[window-1:]
    squared_diffs = [(o - s) ** 2 for o, s in zip(orig_zone, smoothed)]
    return math.sqrt(sum(squared_diffs) / len(squared_diffs))

class TestVariant12ExtraStat:
    # Ручные эталонные значения для ряда [1, 2, 3, 4, 5]
    def test_rmse_manual_calculation(self):
        data = [1.0, 2.0, 3.0, 4.0, 5.0]
        
        # Окно 2: SMA = [1.5, 2.5, 3.5, 4.5]. Зона i>=1: [2,3,4,5]. RMSE = 0.5
        sma_2 = simple_moving_average(data, 2)
        rmse_2 = calculate_rmse(data, sma_2, 2)
        assert rmse_2 == pytest.approx(0.5)

        # Окно 3: SMA = [2, 3, 4]. Зона i>=2: [3,4,5]. RMSE = 1.0
        sma_3 = simple_moving_average(data, 3)
        rmse_3 = calculate_rmse(data, sma_3, 3)
        assert rmse_3 == pytest.approx(1.0)

        # Лучшее окно (с минимальным RMSE) — это 2
        assert min([(rmse_2, 2), (rmse_3, 3)])[1] == 2

# ==========================================
# 3. Скользящее сглаживание: SMA (list/deque) и EMA
# ==========================================
class TestVariant12MovingAverage:
    def test_sma_list_vs_deque(self):
        rng = random.Random(42)
        data = [rng.uniform(0, 100) for _ in range(200)]
        for w in (1, 5, 10, 20):
            assert simple_moving_average(data, w) == pytest.approx(simple_moving_average_deque(data, w))

    def test_ema_calculation(self):
        data = [10.0, 20.0, 30.0]
        alpha = 0.5
        # EMA[0] = 10
        # EMA[1] = 0.5*20 + 0.5*10 = 15
        # EMA[2] = 0.5*30 + 0.5*15 = 22.5
        assert exponential_moving_average(data, alpha) == pytest.approx([10.0, 15.0, 22.5])

# ==========================================
# 4. Краевой кейс: невалидные окна
# ==========================================
class TestVariant12EdgeCase:
    def test_invalid_windows_are_skipped(self):
        """Окна -2 и 2000 недопустимы при n=100, программа должна их отбросить."""
        r = run_cli("--window", "-2", "2000", "10", "--n", "100")
        
        # Успешный код возврата, так как окно 10 валидно
        assert r.returncode == 0
        
        # Предупреждения в stderr
        assert "недопустимо" in r.stderr
        assert "-2" in r.stderr
        assert "2000" in r.stderr
        
        # Расчет для валидного окна в stdout
        assert "Окно k = 10" in r.stdout
        
    def test_all_windows_invalid(self):
        """Если все окна невалидны — код 1."""
        r = run_cli("--window", "-5", "1000", "--n", "100")
        assert r.returncode == 1
        assert "не передано ни одного валидного окна" in r.stderr

# ==========================================
# 5. Интеграция в CLI
# ==========================================
class TestVariant12CLI:
    def test_best_window_output(self):
        """Проверка, что CLI выводит лучший показатель."""
        r = run_cli("--n", "100", "--window", "5", "10")
        assert r.returncode == 0
        assert "ЛУЧШЕЕ ОКНО:" in r.stdout
        assert "минимальное СКО" in r.stdout

    def test_invalid_flag_error(self):
        """Проверка кода возврата при передаче неправильного флага."""
        r = run_cli("--window", "abc") # передаем строку вместо int
        assert r.returncode != 0 # argparse должен вернуть 2