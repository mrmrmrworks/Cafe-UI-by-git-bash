"""
app.py
Веб-интерфейс (Flask) поверх той же логики, что и консольная версия
(main.py / models.py / storage.py / report_gen.py).

Запуск:
    pip install flask
    python app.py
Затем открыть http://127.0.0.1:5000 в браузере.
"""

from datetime import datetime, timedelta

try:
    from flask import Flask, render_template, request, redirect, url_for, flash, abort  # type: ignore[import]
except ImportError as exc:
    raise ImportError(
        "Flask is required to run this application. Install it with: pip install flask."
    ) from exc

from models import Slot
from storage import load_slots, save_slots
from report_gen import build_schedule_html

app = Flask(__name__)
app.secret_key = "dev-secret-key-change-me"  # для flash-сообщений


# ---------------------------------------------------------------------------
# Вспомогательные функции
# ---------------------------------------------------------------------------

def get_slot_or_404(slots, index_1based: int) -> Slot:
    """Достаёт слот по 1-based номеру (как в консольном меню)."""
    if not (1 <= index_1based <= len(slots)):
        abort(404)
    return slots[index_1based - 1]


def sorted_slots(slots):
    return sorted(slots, key=lambda s: s.start)


# ---------------------------------------------------------------------------
# Главная страница
# ---------------------------------------------------------------------------

@app.route("/")
def index():
    slots = load_slots()
    total = len(slots)
    occupied = len([s for s in slots if s.status == "занят"])
    free = total - occupied
    return render_template("index.html", total=total, occupied=occupied, free=free)


# ---------------------------------------------------------------------------
# Мастер
# ---------------------------------------------------------------------------

@app.route("/master")
def master_menu():
    return render_template("master_menu.html")


@app.route("/master/slots")
def master_slots():
    slots = load_slots()
    numbered = list(enumerate(sorted_slots(slots), start=1))
    return render_template("slots_list.html", numbered=numbered)


@app.route("/master/create", methods=["GET", "POST"])
def master_create():
    if request.method == "GET":
        return render_template("create_slots.html")

    date_str = request.form.get("date", "").strip()
    start_time_str = request.form.get("start_time", "").strip()
    end_time_str = request.form.get("end_time", "").strip()
    duration_str = request.form.get("duration", "").strip()

    try:
        day = datetime.strptime(date_str, "%Y-%m-%d")
        start_time = datetime.strptime(start_time_str, "%H:%M").time()
        end_time = datetime.strptime(end_time_str, "%H:%M").time()
        duration = int(duration_str)
        if duration <= 0:
            raise ValueError("duration must be positive")
    except ValueError:
        flash("Ошибка: проверьте формат даты/времени/числа.", "error")
        return redirect(url_for("master_create"))

    slots = load_slots()

    current = datetime.combine(day, start_time)
    end_of_day = datetime.combine(day, end_time)

    new_slots = []
    while current + timedelta(minutes=duration) <= end_of_day:
        new_slots.append(Slot(start=current, duration_minutes=duration))
        current += timedelta(minutes=duration)

    conflicts = []
    for new_slot in new_slots:
        for existing_slot in slots:
            if new_slot.overlaps(existing_slot):
                conflicts.append((new_slot, existing_slot))

    if conflicts:
        example = (
            f"Пример конфликта: новый {conflicts[0][0].start.strftime('%H:%M')} "
            f"пересекается с существующим {conflicts[0][1].start.strftime('%H:%M')}."
        )
        flash(f"Ошибка: {len(conflicts)} новых слотов пересекаются с уже существующими. Слоты не созданы.", "error")
        flash(example, "error")
        return redirect(url_for("master_create"))

    if not new_slots:
        flash("Ничего не создано: проверьте, что время окончания позже времени начала.", "error")
        return redirect(url_for("master_create"))

    slots.extend(new_slots)
    save_slots(slots)
    flash(f"Создано слотов: {len(new_slots)}", "success")
    return redirect(url_for("master_slots"))


@app.route("/master/schedule", methods=["GET", "POST"])
def master_schedule():
    if request.method == "GET":
        return render_template("schedule_form.html")

    date_str = request.form.get("week_start", "").strip()
    try:
        week_start = datetime.strptime(date_str, "%Y-%m-%d")
    except ValueError:
        flash("Ошибка: неверный формат даты.", "error")
        return redirect(url_for("master_schedule"))

    slots = load_slots()
    nav = (
        '<div style="text-align:center;margin-bottom:16px;">'
        f'<a href="{url_for("index")}" style="color:#8A6B81;font-size:13px;">← На главную</a>'
        "</div>"
    )
    html = build_schedule_html(slots, week_start, css_href=url_for("static", filename="style.css"), extra_nav=nav)
    return html


# ---------------------------------------------------------------------------
# Клиент
# ---------------------------------------------------------------------------

@app.route("/client")
def client_menu():
    return render_template("client_menu.html")


@app.route("/client/free")
def client_free():
    slots = load_slots()
    numbered = [(i, s) for i, s in enumerate(sorted_slots(slots), start=1) if s.status == "свободен"]
    return render_template("free_slots.html", numbered=numbered)


@app.route("/client/book/<int:index>", methods=["GET", "POST"])
def client_book(index):
    slots = load_slots()
    ordered = sorted_slots(slots)
    slot = get_slot_or_404(ordered, index)

    if slot.status != "свободен":
        flash("Этот слот уже занят — выберите другой.", "error")
        return redirect(url_for("client_free"))

    if request.method == "GET":
        return render_template("book_slot.html", index=index, slot=slot)

    name = request.form.get("name", "").strip()
    if not name:
        flash("Ошибка: укажите имя.", "error")
        return redirect(url_for("client_book", index=index))

    # Находим тот же слот в исходном (несортированном) списке и бронируем.
    for s in slots:
        if s is slot or (s.start == slot.start and s.duration_minutes == slot.duration_minutes):
            s.book(name)
            break

    save_slots(slots)
    flash(f"Вы записаны: {slot}", "success")
    return redirect(url_for("client_menu"))


@app.route("/client/cancel")
def client_cancel_list():
    slots = load_slots()
    numbered = [(i, s) for i, s in enumerate(sorted_slots(slots), start=1) if s.status == "занят"]
    return render_template("cancel_list.html", numbered=numbered)


@app.route("/client/cancel/<int:index>", methods=["POST"])
def client_cancel(index):
    slots = load_slots()
    ordered = sorted_slots(slots)
    slot = get_slot_or_404(ordered, index)

    if slot.status == "свободен":
        flash("Этот слот и так свободен.", "error")
        return redirect(url_for("client_cancel_list"))

    freed_client = slot.client_name
    for s in slots:
        if s.start == slot.start and s.duration_minutes == slot.duration_minutes and s.status == "занят":
            s.cancel()
            break

    save_slots(slots)
    flash(f"Запись клиента «{freed_client}» отменена, слот освобождён.", "success")
    return redirect(url_for("client_cancel_list"))


if __name__ == "__main__":
    app.run(debug=True)
