"""Сортировка множества id по полю записи и направлению."""

KEYS = {"id", "date", "product", "volume", "destination", "transport", "status"}

def sort_ids(reg, ids, key="date", reverse=False):
    if key not in KEYS:
        raise ValueError(f"неизвестный ключ сортировки: {key!r}")
    return sorted(ids, key=lambda sid: reg.records[sid][key], reverse=reverse)

def sort_by_keys(reg, ids, *keys, reverse=False):
    """Сортировка по нескольким полям с тай-брейком по id (6.2)."""
    for k in keys:
        if k not in KEYS:
            raise ValueError(f"неизвестный ключ сортировки: {k!r}")
            
    # (sid,) в конце гарантирует детерминированный порядок при равных ключах
    return sorted(ids, 
                  key=lambda sid: tuple(reg.records[sid][k] for k in keys) + (sid,),
                  reverse=reverse)

def binary_search(reg, ids_sorted, key, value):
    """Бинарный поиск id по значению поля (6.2)."""
    lo, hi = 0, len(ids_sorted) - 1
    while lo <= hi:
        mid = (lo + hi) // 2
        mid_val = reg.records[ids_sorted[mid]][key]
        if mid_val == value:
            return ids_sorted[mid]
        elif mid_val < value:
            lo = mid + 1
        else:
            hi = mid - 1
    return None