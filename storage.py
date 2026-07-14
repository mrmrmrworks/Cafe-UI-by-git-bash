"""
storage.py
Сохранение и загрузка списка слотов в JSON-файл.
"""

import json
import os
from models import Slot

FILENAME = "slots.json"


def load_slots(filename: str = FILENAME) -> list[Slot]:
    if not os.path.exists(filename):
        return []

    with open(filename, "r", encoding="utf-8") as f:
        raw_data = json.load(f)

    return [Slot.from_dict(item) for item in raw_data]


def save_slots(slots: list[Slot], filename: str = FILENAME) -> None:
    raw_data = [slot.to_dict() for slot in slots]
    with open(filename, "w", encoding="utf-8") as f:
        json.dump(raw_data, f, ensure_ascii=False, indent=2)
