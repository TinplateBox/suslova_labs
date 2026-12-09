import json
import os
import models
from models import FIELDS, make_shipment, DICTS


class Registry:
    def __init__(self, path="shipments.json"):
        self.path = path
        self.records = {}
        self.by_product = {}
        self.by_destination = {}
        self.by_status = {}
        self.load()

    def _index_add(self, rec):
        for index, field in ((self.by_product, "product"),
                             (self.by_destination, "destination"),
                             (self.by_status, "status")):
            index.setdefault(rec[field], set()).add(rec["id"])

    def _index_remove(self, rec):
        for index, field in ((self.by_product, "product"),
                             (self.by_destination, "destination"),
                             (self.by_status, "status")):
            ids = index.get(rec[field])
            if ids is not None:
                ids.discard(rec["id"])
                if not ids:
                    del index[rec[field]]

    def _rebuild_indexes(self):
        self.by_product.clear()
        self.by_destination.clear()
        self.by_status.clear()
        for rec in self.records.values():
            self._index_add(rec)

    def load(self):
        if not os.path.exists(self.path):
            return
        try:
            with open(self.path, encoding="utf-8") as fh:
                raw = json.load(fh)
        except (json.JSONDecodeError, OSError) as exc:
            print(f"предупреждение: не удалось прочитать {self.path}: {exc}")
            return
        self.records = {int(k): v for k, v in raw.items()}
        self._rebuild_indexes()

    def save(self):
        with open(self.path, "w", encoding="utf-8") as fh:
            json.dump(self.records, fh, ensure_ascii=False, indent=2)

    def next_id(self):
        return max(self.records, default=0) + 1

    def add(self, rec):
        old = self.records.get(rec["id"])
        if old is not None:
            self._index_remove(old)
        self.records[rec["id"]] = rec
        self._index_add(rec)
        self.save()

    def delete(self, shipment_id):
        rec = self.records.pop(shipment_id, None)
        if rec is not None:
            self._index_remove(rec)
            self.save()
        return rec is not None

    def get(self, shipment_id):
        return self.records.get(shipment_id)

    def all_ids(self):
        return set(self.records)

    # 6.2
    def remove_reference(self, name, value):
        """Меню 8. Проверяет ссылки перед удалением из справочника."""
        if name not in DICTS:
            raise KeyError(f"нет такого справочника: {name!r}")
        
        used = []
        if name == "products":
            ids = self.by_product.get(value, set())
            if ids:
                used.append(f"by_product: {len(ids)} записей")
        elif name == "statuses":
            ids = self.by_status.get(value, set())
            if ids:
                used.append(f"by_status: {len(ids)} записей")
        elif name == "transports":
            count = sum(1 for r in self.records.values() if r["transport"] == value)
            if count:
                used.append(f"records: {count} записей (индекса нет)")
                
        if used:
            return False, "значение используется — " + "; ".join(used)
        
        ok = models.remove_reference(name, value)
        return ok, "" if ok else "значения нет в справочнике"

    def edit(self, shipment_id, **fields):
        """Меню 9. Снимает старые индексы, обновляет поля, ставит новые."""
        rec = self.records.get(shipment_id)
        if rec is None or not fields:
            return rec is not None
        
        self._index_remove(rec)
        for k, v in fields.items():
            rec[k] = v
        self._index_add(rec)
        self.save()
        return True