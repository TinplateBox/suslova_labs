"""Реестр отгрузок: словарь записей + словари-индексы."""
import json
import os

from models import FIELDS, make_shipment


class Registry:
    def __init__(self, path="shipments.json"):
        self.path = path
        self.records = {}          # id -> запись (dict)
        self.by_product = {}       # значение -> set[int]
        self.by_destination = {}
        self.by_status = {}
        self.load()

    # ---------- индексы ----------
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
                if not ids:                     # ключ удаляем, а не оставляем set()
                    del index[rec[field]]

    def _rebuild_indexes(self):
        self.by_product.clear()
        self.by_destination.clear()
        self.by_status.clear()
        for rec in self.records.values():
            self._index_add(rec)

    # ---------- персистентность ----------
    def load(self):
        if not os.path.exists(self.path):
            return
        with open(self.path, encoding="utf-8") as fh:
            raw = json.load(fh)
        self.records = {int(k): v for k, v in raw.items()}
        self._rebuild_indexes()

    def save(self):
        with open(self.path, "w", encoding="utf-8") as fh:
            json.dump(self.records, fh, ensure_ascii=False, indent=2)

    # ---------- операции ----------
    def next_id(self):
        return max(self.records, default=0) + 1

    def add(self, rec):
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

    # ---------- 5.2.2 редактирование ----------
    def edit(self, shipment_id, **fields):
        """Меняет запись с пересборкой индексов по изменяемым полям.
        Возвращает True/False (найдено/нет)."""
        rec = self.records.get(shipment_id)
        if rec is None:
            return False
        for k in fields:
            if k == "id" or k not in FIELDS:
                raise ValueError(f"нельзя редактировать поле: {k!r}")

        merged = {**rec, **fields}
        # пересобираем запись и заодно заново валидируем справочниками
        new_rec = make_shipment(
            merged["id"], merged["date"], merged["product"],
            merged["volume"], merged["destination"],
            merged["transport"], merged["status"],
        )
        # сначала снять старые ссылки, потом положить новые — иначе индексы врут
        self._index_remove(rec)
        self.records[shipment_id] = new_rec
        self._index_add(new_rec)
        self.save()
        return True