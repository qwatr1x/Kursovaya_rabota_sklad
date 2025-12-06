from tables.base_table import BaseTableForm
from utils import create_labeled_entry
import tkinter as tk
from tkinter import messagebox
from db import get_connection

class PositionForm(BaseTableForm):
    def __init__(self, parent):
        columns = [
            ("position_id", "ID", False),
            ("title", "Должность", True)
        ]
        super().__init__(parent, "Должности", "positions", columns, "position_id")

    def add_record(self):
        add_win = tk.Toplevel(self.window)
        add_win.title("Новая должность")
        title_ent = create_labeled_entry(add_win, "Название:", 0)

        def save():
            try:
                with get_connection() as conn:
                    cur = conn.cursor()
                    cur.execute("INSERT INTO positions (title) VALUES (%s)", (title_ent.get(),))
                self.load_data()
                add_win.destroy()
            except Exception as e:
                messagebox.showerror("Ошибка", str(e))

        tk.Button(add_win, text="Сохранить", command=save).grid(row=1, column=0, columnspan=2, pady=10)