"""
main.py
Консольное меню: мастер создаёт слоты, клиент записывается.
"""

from datetime import datetime, timedelta
from models import Slot
from storage import load_slots, save_slots
from report_gen import generate_schedule_html


def show_main_menu():
    print("\n--- Очередь ---")
    print("1. Меню мастера")
    print("2. Меню клиента")
    print("3. Выход")


def master_menu(slots: list[Slot]):
    print("\n-- Меню мастера --")
    print("1. Создать слоты на день")
    print("2. Показать все слоты")
    print("3. Сгенерировать HTML-расписание на неделю")
    print("4. Назад")
    choice = input("Выберите пункт: ").strip()

    if choice == "1":
        create_day_slots(slots)
    elif choice == "2":
        show_slots(slots)
    elif choice == "3":
        generate_weekly_schedule(slots)
    elif choice == "4":
        return
    else:
        print("Неверный пункт меню.")


def generate_weekly_schedule(slots: list[Slot]):
    date_str = input("Дата начала недели, желательно понедельник (ГГГГ-ММ-ДД): ").strip()
    try:
        week_start = datetime.strptime(date_str, "%Y-%m-%d")
    except ValueError:
        print("Ошибка: неверный формат даты.")
        return

    generate_schedule_html(slots, week_start)
    print("Готово: schedule.html создан.")


def create_day_slots(slots: list[Slot]):
    date_str = input("Дата (ГГГГ-ММ-ДД): ").strip()
    start_time_str = input("Время начала (например 09:00): ").strip()
    end_time_str = input("Время окончания (например 18:00): ").strip()
    duration_str = input("Длительность одного слота в минутах (например 30): ").strip()

    try:
        day = datetime.strptime(date_str, "%Y-%m-%d")
        start_time = datetime.strptime(start_time_str, "%H:%M").time()
        end_time = datetime.strptime(end_time_str, "%H:%M").time()
        duration = int(duration_str)
    except ValueError:
        print("Ошибка: проверьте формат даты/времени/числа.")
        return

    current = datetime.combine(day, start_time)
    end_of_day = datetime.combine(day, end_time)

    new_slots = []
    while current + timedelta(minutes=duration) <= end_of_day:
        new_slots.append(Slot(start=current, duration_minutes=duration))
        current += timedelta(minutes=duration)

    # Проверяем каждый новый слот на пересечение с уже существующими слотами
    conflicts = []
    for new_slot in new_slots:
        for existing_slot in slots:
            if new_slot.overlaps(existing_slot):
                conflicts.append((new_slot, existing_slot))

    if conflicts:
        print(f"Ошибка: {len(conflicts)} новых слотов пересекаются с уже существующими. Слоты не созданы.")
        print(f"Пример конфликта: новый {conflicts[0][0].start.strftime('%H:%M')} "
              f"пересекается с существующим {conflicts[0][1].start.strftime('%H:%M')}.")
        return

    slots.extend(new_slots)
    save_slots(slots)
    print(f"Создано слотов: {len(new_slots)}")


def show_slots(slots: list[Slot], only_free: bool = False):
    visible = [s for s in slots if not only_free or s.status == "свободен"]

    if not visible:
        print("Слотов нет.")
        return

    for i, slot in enumerate(slots, start=1):
        if only_free and slot.status != "свободен":
            continue
        print(f"{i}. {slot}")


def client_menu(slots: list[Slot]):
    print("\n-- Меню клиента --")
    print("1. Показать свободные слоты")
    print("2. Записаться по номеру")
    print("3. Отменить запись по номеру")
    print("4. Назад")
    choice = input("Выберите пункт: ").strip()

    if choice == "1":
        show_slots(slots, only_free=True)
    elif choice == "2":
        book_slot(slots)
    elif choice == "3":
        cancel_slot(slots)
    elif choice == "4":
        return
    else:
        print("Неверный пункт меню.")


def cancel_slot(slots: list[Slot]):
    show_slots(slots)
    if not slots:
        return

    try:
        index = int(input("Номер слота для отмены записи: "))
    except ValueError:
        print("Ошибка: введите число.")
        return

    if not (1 <= index <= len(slots)):
        print("Такого номера нет в списке.")
        return

    slot = slots[index - 1]
    if slot.status == "свободен":
        print("Этот слот и так свободен.")
        return

    freed_client = slot.client_name
    slot.cancel()
    save_slots(slots)
    print(f"Запись клиента «{freed_client}» отменена, слот освобождён.")


def book_slot(slots: list[Slot]):
    show_slots(slots, only_free=True)
    if not slots:
        return

    try:
        index = int(input("Номер слота для записи: "))
    except ValueError:
        print("Ошибка: введите число.")
        return

    if not (1 <= index <= len(slots)):
        print("Такого номера нет в списке.")
        return

    slot = slots[index - 1]
    name = input("Ваше имя: ").strip()

    try:
        slot.book(name)
    except ValueError as error:
        print(f"Ошибка: {error}")
        return

    save_slots(slots)
    print(f"Вы записаны: {slot}")


def main():
    slots = load_slots()

    while True:
        show_main_menu()
        choice = input("Выберите пункт: ").strip()

        if choice == "1":
            master_menu(slots)
        elif choice == "2":
            client_menu(slots)
        elif choice == "3":
            print("До встречи!")
            break
        else:
            print("Неверный пункт меню.")


if __name__ == "__main__":
    main()
