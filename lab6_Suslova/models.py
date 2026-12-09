"""Поля записи отгрузки и справочники, загружаемые из dicts.json."""
import json
import os

FIELDS = ("id", "date", "product", "volume", "destination", "transport", "status")
DICT_PATH = "dicts.json"

_DEFAULTS = {
    "products": ["АИ-92", "АИ-95", "АИ-100", "ДТ", "мазут М-100",
                 "бензин-растворитель", "СУГ"],
    "statuses": ["план", "погрузка", "в пути", "доставлено", "отменено"],
    "transports": ["жд", "авто", "труба", "вода"],
}

def _defaults_as_sets():
    return {k: set(v) for k, v in _DEFAULTS.items()}

def _load_dicts():
    if not os.path.exists(DICT_PATH):
        return _defaults_as_sets()
    try:
        with open(DICT_PATH, encoding="utf-8") as fh:
            raw = json.load(fh)
    except (json.JSONDecodeError, OSError) as exc:
        print(f"предупреждение: не удалось прочитать {DICT_PATH}: {exc}")
        return _defaults_as_sets()
    merged = _defaults_as_sets()
    for name, values in raw.items():
        if isinstance(values, list):
            merged[name] = set(values)
    return merged

DICTS = _load_dicts()
PRODUCTS = DICTS["products"]
STATUSES = DICTS["statuses"]
TRANSPORT = DICTS["transports"]
DATE_FMT = "%Y-%m-%d"


def _save_dicts():
    """Единая точка записи dicts.json (для add_reference и remove_reference)."""
    with open(DICT_PATH, "w", encoding="utf-8") as fh:
        json.dump({k: sorted(v) for k, v in DICTS.items()}, 
                  fh, ensure_ascii=False, indent=2)


def add_reference(name, value):
    if name not in DICTS:
        raise KeyError(f"нет такого справочника: {name!r}")
    if value in DICTS[name]:
        return False
    DICTS[name].add(value)
    _save_dicts()
    return True


def remove_reference(name, value):
    """Убирает значение из DICTS и пишет на диск. Ссылки записей не трогает."""
    if name not in DICTS:
        raise KeyError(f"нет такого справочника: {name!r}")
    if value not in DICTS[name]:
        return False
    DICTS[name].discard(value)
    _save_dicts()
    return True


def make_shipment(shipment_id, date, product, volume, destination,
                  transport, status):
    if product not in PRODUCTS:
        raise ValueError(f"нефтепродукт не из справочника: {product!r}")
    if status not in STATUSES:
        raise ValueError(f"статус не из справочника: {status!r}")
    if transport not in TRANSPORT:
        raise ValueError(f"транспорт не из справочника: {transport!r}")
    try:
        volume = float(volume)
    except (TypeError, ValueError):
        raise ValueError(f"объём должен быть числом: {volume!r}")
    if not (0 < volume < 100_000):
        raise ValueError(f"объём вне диапазона (0; 100000): {volume}")
    return {
        "id": int(shipment_id),
        "date": date,
        "product": product,
        "volume": volume,
        "destination": destination.strip(),
        "transport": transport,
        "status": status,
    }