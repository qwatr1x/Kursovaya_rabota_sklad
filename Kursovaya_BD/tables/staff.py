from tables.base_table import BaseTableForm
from utils import create_labeled_entry, create_labeled_combobox
import tkinter as tk
from tkinter import messagebox
from db import get_connection

class StaffForm(BaseTableForm):
    def __init__(self, parent):
        columns = [
            ("staff_id", "ID", False),
            ("inn", "ИНН", True),
            ("full_name", "ФИО", True),
            ("position_id", "Должность (ID)", True),
            ("warehouse_id", "Склад (ID)", True),
            ("hired_at", "Дата приёма", True)
        ]
        super().__init__(parent, "Персонал", "staff", columns, "staff_id")

    def add_record(self):
        add_win = tk.Toplevel(self.window)
        add_win.title("Новый сотрудник")

        with get_connection() as conn:
            cur = conn.cursor()
            cur.execute("SELECT position_id, title FROM positions")
            positions = cur.fetchall()
            pos_map = {p[1]: p[0] for p in positions}
            pos_names = [p[1] for p in positions]

            cur.execute("SELECT warehouse_id, name FROM warehouses")
            warehouses = cur.fetchall()
            wh_map = {w[1]: w[0] for w in warehouses}
            wh_names = [w[1] for w in warehouses]

        inn_ent = create_labeled_entry(add_win, "ИНН (12 цифр):", 0)
        name_ent = create_labeled_entry(add_win, "ФИО:", 1)
        pos_combo = create_labeled_combobox(add_win, "Должность:", pos_names, 2)
        wh_combo = create_labeled_combobox(add_win, "Склад:", wh_names, 3)
        date_ent = create_labeled_entry(add_win, "Дата приёма (ГГГГ-ММ-ДД):", 4, "2025-01-01")

        def save():
            try:
                pos_id = pos_map.get(pos_combo.get())
                wh_id = wh_map.get(wh_combo.get())
                if pos_id is None or wh_id is None:
                    raise ValueError("Выберите должность и склад")
                with get_connection() as conn:
                    cur = conn.cursor()
                    cur.execute("""
                        INSERT INTO staff (inn, full_name, position_id, warehouse_id, hired_at)
                        VALUES (%s, %s, %s, %s, %s)
                    """, (inn_ent.get(), name_ent.get(), pos_id, wh_id, date_ent.get()))
                self.load_data()
                add_win.destroy()
            except Exception as e:
                messagebox.showerror("Ошибка", str(e))

        tk.Button(add_win, text="Сохранить", command=save).grid(row=5, column=0, columnspan=2, pady=10)