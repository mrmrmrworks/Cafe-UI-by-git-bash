"""
report_gen.py
Генерирует HTML-страницу "Расписание на неделю": 7 колонок-дней,
слоты как карточки, плюс блок статистики.
"""

from datetime import datetime, timedelta
from collections import Counter
from models import Slot

DAY_NAMES = ["Понедельник", "Вторник", "Среда", "Четверг", "Пятница", "Суббота", "Воскресенье"]


def build_schedule_html(slots: list[Slot], week_start: datetime, css_href: str = "templates/style.css",
                         extra_nav: str = "") -> str:
    """Строит HTML-страницу расписания и возвращает её как строку (без записи в файл)."""
    week_dates = [week_start + timedelta(days=i) for i in range(7)]

    # Группируем слоты по дате (только те, что попадают в эту неделю)
    slots_by_date = {d.date(): [] for d in week_dates}
    for slot in slots:
        slot_date = slot.start.date()
        if slot_date in slots_by_date:
            slots_by_date[slot_date].append(slot)

    # --- Статистика недели ---
    week_slots = [s for day_slots in slots_by_date.values() for s in day_slots]
    total = len(week_slots)
    occupied = len([s for s in week_slots if s.status == "занят"])
    occupancy_percent = (occupied / total * 100) if total > 0 else 0

    hour_counter = Counter(s.start.hour for s in week_slots if s.status == "занят")
    if hour_counter:
        popular_hour, popular_count = hour_counter.most_common(1)[0]
        popular_hour_str = f"{popular_hour:02d}:00 ({popular_count} записей)"
    else:
        popular_hour_str = "— нет записей —"

    # --- Колонки дней ---
    columns_html = ""
    for i, day_date in enumerate(week_dates):
        day_slots = sorted(slots_by_date[day_date.date()], key=lambda s: s.start)
        cards_html = ""
        for slot in day_slots:
            css_class = "slot-card occupied" if slot.status == "занят" else "slot-card free"
            time_label = slot.start.strftime("%H:%M")
            sub_label = slot.client_name if slot.status == "занят" else "свободен"
            cards_html += f"""
            <div class="{css_class}">
                <span class="slot-time">{time_label}</span>
                <span class="slot-sub">{sub_label}</span>
            </div>"""

        if not day_slots:
            cards_html = '<p class="empty">Нет слотов</p>'

        columns_html += f"""
        <div class="day-column">
            <div class="day-header">
                <span class="day-name">{DAY_NAMES[i]}</span>
                <span class="day-date">{day_date.strftime('%d.%m')}</span>
            </div>
            <div class="day-cards">
                {cards_html}
            </div>
        </div>"""

    html = f"""<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Очередь — расписание на неделю</title>
<link rel="stylesheet" href="{css_href}">
</head>
<body>
    <div class="page">
        {extra_nav}
        <header class="page-header">
            <span class="eyebrow">Расписание мастера</span>
            <h1>Неделя {week_start.strftime('%d.%m')} – {week_dates[-1].strftime('%d.%m.%Y')}</h1>
        </header>

        <div class="stats-bar">
            <div class="stat">
                <span class="stat-value">{occupancy_percent:.0f}%</span>
                <span class="stat-label">занятость недели</span>
            </div>
            <div class="stat">
                <span class="stat-value">{occupied}/{total}</span>
                <span class="stat-label">записей / слотов</span>
            </div>
            <div class="stat">
                <span class="stat-value">{popular_hour_str}</span>
                <span class="stat-label">самый популярный час</span>
            </div>
        </div>

        <div class="week-grid">
            {columns_html}
        </div>
    </div>
</body>
</html>"""

    return html


def generate_schedule_html(slots: list[Slot], week_start: datetime, filename: str = "schedule.html") -> None:
    """Строит HTML-страницу расписания и сохраняет её в файл (поведение как раньше)."""
    html = build_schedule_html(slots, week_start)
    with open(filename, "w", encoding="utf-8") as f:
        f.write(html)
