"""Поиск: один критерий – словарь-индекс, несколько – пересечение множеств."""

def intersect(sets):
    result = None
    for s in sets:
        result = s if result is None else result & s
    return result or set()

def by_product(reg, value):
    return set(reg.by_product.get(value, ()))

def by_destination_exact(reg, value):
    """Точный поиск по индексу (O(1))."""
    return set(reg.by_destination.get(value, ()))

def by_destination(reg, value):
    """Поиск по подстроке (O(n)), как требует 6.2."""
    needle = value.strip()
    if not needle:
        return set()
    return {sid for sid, rec in reg.records.items() 
            if needle in rec["destination"]}

def by_status(reg, value):
    return set(reg.by_status.get(value, ()))

def by_date_range(reg, date_from, date_to):
    ids = set()
    for sid, rec in reg.records.items():
        if date_from <= rec["date"] <= date_to:
            ids.add(sid)
    return ids

def by_volume_range(reg, lo, hi):
    ids = set()
    for sid, rec in reg.records.items():
        if lo <= rec["volume"] <= hi:
            ids.add(sid)
    return ids

def multi(reg, *, product=None, destination=None, status=None,
          date_from=None, date_to=None, volume_lo=None, volume_hi=None):
    sets = []
    if product:
        sets.append(by_product(reg, product))
    if destination:
        sets.append(by_destination(reg, destination))  # здесь теперь подстрока
    if status:
        sets.append(by_status(reg, status))
    if date_from is not None or date_to is not None:
        sets.append(by_date_range(reg, date_from or "", date_to or "9999-12-31"))
    if volume_lo is not None or volume_hi is not None:
        sets.append(by_volume_range(reg, volume_lo or 0, volume_hi or 1e18))
    return intersect(sets)