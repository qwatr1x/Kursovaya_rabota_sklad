from tables.base_table import BaseTableForm
from utils import create_labeled_entry
import tkinter as tk
from tkinter import messagebox
from db import get_connection

class WarehouseForm(BaseTableForm):
    def __init__(self, parent):
        columns = [
            ("warehouse_id", "ID", False),
            ("name", "Название", True),
            ("manager_name", "Руководитель", True),
            ("address", "Адрес", True),
            ("created_at", "Дата создания", True)
        ]
        super().__init__(parent, "Склады", "warehouses", columns, "warehouse_id")

    def add_record(self):
        add_win = tk.Toplevel(self.window)
        add_win.title("Новый склад")
        name_ent = create_labeled_entry(add_win, "Название:", 0)
        manager_ent = create_labeled_entry(add_win, "Руководитель:", 1)
        addr_ent = create_labeled_entry(add_win, "Адрес:", 2)
        date_ent = create_labeled_entry(add_win, "Дата (ГГГГ-ММ-ДД):", 3, "2025-01-01")

        def save():
            try:
                with get_connection() as conn:
                    cur = conn.cursor()
                    cur.execute("""
                        INSERT INTO warehouses (name, manager_name, address, created_at)
                        VALUES (%s, %s, %s, %s)
                    """, (name_ent.get(), manager_ent.get(), addr_ent.get(), date_ent.get()))
                self.load_data()
                add_win.destroy()
            except Exception as e:
                messagebox.showerror("Ошибка", str(e))

        tk.Button(add_win, text="Сохранить", command=save).grid(row=4, column=0, columnspan=2, pady=10)