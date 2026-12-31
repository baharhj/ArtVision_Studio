
import json
import os
import uuid
from dataclasses import dataclass, field
from datetime import datetime

import numpy as np

from core.image_loader import save_image
from core.shape_detector import Shape, SHAPE_TYPES


@dataclass
class Record:
    id: str
    date: str
    image_name: str
    image_path: str
    image_width: int
    image_height: int
    shapes: list
    rejected: int = 0
    settings: dict = field(default_factory=dict)

    def counts(self):
        counts = {t: 0 for t in SHAPE_TYPES}
        for shape in self.shapes:
            counts[shape.kind] += 1
        return counts


def make_record(loaded, result, settings):
    now = datetime.now()
    return Record(
        id=f"{now:%Y%m%d_%H%M%S}_{uuid.uuid4().hex[:6]}",
        date=f"{now:%Y-%m-%d %H:%M:%S}",
        image_name=loaded.name, image_path=loaded.path,
        image_width=loaded.width, image_height=loaded.height,
        shapes=result.shapes, rejected=result.rejected, settings=settings,
    )


def _shape_to_dict(shape):
    data = dict(vars(shape))
    data["contour"] = shape.contour.tolist()
    return data


def _shape_from_dict(data):
    data = dict(data)
    data["contour"] = np.array(data["contour"], dtype=np.int32)
    data["center"] = tuple(data["center"])
    data["bbox"] = tuple(data["bbox"])
    return Shape(**data)


class HistoryManager:
    def __init__(self, folder):
        self.folder = folder
        os.makedirs(folder, exist_ok=True)

    def _path(self, record_id, extension):
        return os.path.join(self.folder, record_id + extension)

    def image_path(self, record_id):
        return self._path(record_id, ".png")

    def add(self, record, annotated):
        data = dict(vars(record))
        data["shapes"] = [_shape_to_dict(s) for s in record.shapes]
        save_image(self.image_path(record.id), annotated)
        temp = self._path(record.id, ".tmp")
        with open(temp, "w", encoding="utf-8") as file:
            json.dump(data, file, ensure_ascii=False)
        os.replace(temp, self._path(record.id, ".json"))     # نوشتن امن

    def load_all(self):
        """جدیدترین اول. فایل‌های خراب نادیده گرفته می‌شوند."""
        records = []
        for name in os.listdir(self.folder):
            if not name.endswith(".json"):
                continue
            try:
                with open(os.path.join(self.folder, name), encoding="utf-8") as file:
                    data = json.load(file)
                data["shapes"] = [_shape_from_dict(s) for s in data["shapes"]]
                records.append(Record(**data))
            except (OSError, ValueError, KeyError, TypeError):
                continue
        records.sort(key=lambda r: (r.date, r.id), reverse=True)
        return records

    def delete(self, record_id):
        for extension in (".json", ".png"):
            path = self._path(record_id, extension)
            if os.path.exists(path):
                os.remove(path)

    def clear(self):
        for record in self.load_all():
            self.delete(record.id)

    def statistics(self):
        records = self.load_all()
        totals = {t: 0 for t in SHAPE_TYPES}
        for record in records:
            for kind, count in record.counts().items():
                totals[kind] += count
        return {"images": len(records), "shapes": sum(totals.values()), "by_type": totals,
                "last": records[0] if records else None}
