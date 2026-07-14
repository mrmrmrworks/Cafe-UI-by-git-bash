"""
models.py
Определяет класс Slot — один временной слот в расписании мастера.
"""

from datetime import datetime, timedelta


class Slot:
    def __init__(self, start: datetime, duration_minutes: int, status: str = "свободен", client_name: str = None):
        self.start = start
        self.duration_minutes = duration_minutes
        self.status = status  # "свободен" или "занят"
        self.client_name = client_name

    @property
    def end(self) -> datetime:
        """Время окончания слота = начало + длительность."""
        return self.start + timedelta(minutes=self.duration_minutes)

    def overlaps(self, other: "Slot") -> bool:
        """Проверить, пересекается ли этот слот по времени с другим слотом."""
        return self.start < other.end and other.start < self.end

    def book(self, client_name: str):
        """Записать клиента на этот слот."""
        if self.status == "занят":
            raise ValueError("Этот слот уже занят.")
        self.status = "занят"
        self.client_name = client_name

    def cancel(self):
        """Отменить запись — освободить слот."""
        self.status = "свободен"
        self.client_name = None

    def to_dict(self) -> dict:
        return {
            "start": self.start.isoformat(),
            "duration_minutes": self.duration_minutes,
            "status": self.status,
            "client_name": self.client_name,
        }

    @staticmethod
    def from_dict(data: dict) -> "Slot":
        return Slot(
            start=datetime.fromisoformat(data["start"]),
            duration_minutes=data["duration_minutes"],
            status=data["status"],
            client_name=data.get("client_name"),
        )

    def __str__(self) -> str:
        time_range = f"{self.start.strftime('%Y-%m-%d %H:%M')}–{self.end.strftime('%H:%M')}"
        if self.status == "занят":
            return f"{time_range} | ЗАНЯТ | клиент: {self.client_name}"
        return f"{time_range} | свободен"
