from tables.base_table import BaseTableForm
from utils import create_labeled_entry
import tkinter as tk
from tkinter import messagebox
from db import get_connection

class ProductForm(BaseTableForm):
    def __init__(self, parent):
        columns = [
            ("product_id", "ID", False),
            ("name", "Название", True),
            ("unit", "Ед. изм.", True)
        ]
        super().__init__(parent, "Товары", "products", columns, "product_id")

    def add_record(self):
        add_win = tk.Toplevel(self.window)
        add_win.title("Новый товар")
        name_ent = create_labeled_entry(add_win, "Название:", 0)
        unit_ent = create_labeled_entry(add_win, "Ед. изм. (шт, кг, л, м, упак):", 1, "шт")

        def save():
            try:
                with get_connection() as conn:
                    cur = conn.cursor()
                    cur.execute("INSERT INTO products (name, unit) VALUES (%s, %s)",
                                (name_ent.get(), unit_ent.get()))
                self.load_data()
                add_win.destroy()
            except Exception as e:
                messagebox.showerror("Ошибка", str(e))

        tk.Button(add_win, text="Сохранить", command=save).grid(row=2, column=0, columnspan=2, pady=10)