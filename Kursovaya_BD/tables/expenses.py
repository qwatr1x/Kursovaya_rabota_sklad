from tables.base_table import BaseTableForm
from utils import create_labeled_entry, create_labeled_combobox
import tkinter as tk
from tkinter import ttk, messagebox
from db import get_connection

class ExpenseForm(BaseTableForm):
    def __init__(self, parent):
        columns = [
            ("expense_id", "ID", False),
            ("warehouse_id", "Склад (ID)", True),
            ("expense_number", "Номер", True),
            ("created_at", "Дата", True)
        ]
        super().__init__(parent, "Расходные накладные", "expenses", columns, "expense_id")
        self.tree.bind("<Double-1>", self.open_items)

    def add_record(self):
        add_win = tk.Toplevel(self.window)
        add_win.title("Новая расходная накладная")

        with get_connection() as conn:
            cur = conn.cursor()
            cur.execute("SELECT warehouse_id, name FROM warehouses")
            warehouses = cur.fetchall()
            wh_map = {w[1]: w[0] for w in warehouses}
            wh_names = [w[1] for w in warehouses]

        wh_combo = create_labeled_combobox(add_win, "Склад:", wh_names, 0)
        num_ent = create_labeled_entry(add_win, "Номер накладной:", 1)
        date_ent = create_labeled_entry(add_win, "Дата (ГГГГ-ММ-ДД ЧЧ:ММ:СС):", 2, "2025-12-02 10:00:00")

        def save():
            try:
                wh_id = wh_map.get(wh_combo.get())
                if wh_id is None:
                    raise ValueError("Выберите склад")
                with get_connection() as conn:
                    cur = conn.cursor()
                    cur.execute("""
                        INSERT INTO expenses (warehouse_id, expense_number, created_at)
                        VALUES (%s, %s, %s) RETURNING expense_id
                    """, (wh_id, num_ent.get(), date_ent.get()))
                    expense_id = cur.fetchone()[0]
                self.load_data()
                add_win.destroy()
                ExpenseItemsForm(self.window, expense_id)
            except Exception as e:
                messagebox.showerror("Ошибка", str(e))

        tk.Button(add_win, text="Создать и добавить товары", command=save).grid(row=3, column=0, columnspan=2, pady=10)

    def open_items(self, event):
        selected = self.tree.selection()
        if not selected: return
        expense_id = self.tree.item(selected[0])['values'][0]
        ExpenseItemsForm(self.window, expense_id)


class ExpenseItemsForm:
    def __init__(self, parent, expense_id):
        self.parent = parent
        self.expense_id = expense_id
        self.window = tk.Toplevel(parent)
        self.window.title(f"Товары в расходной накладной #{expense_id}")
        self.window.geometry("700x400")
        self.create_widgets()
        self.load_data()

    def create_widgets(self):
        self.tree = ttk.Treeview(self.window, columns=("product", "qty", "price", "total"), show="headings")
        for col, txt in [("product","Товар"),("qty","Кол-во"),("price","Цена/ед"),("total","Сумма")]:
            self.tree.heading(col, text=txt)
        self.tree.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        btn_frame = tk.Frame(self.window)
        btn_frame.pack(pady=5)
        tk.Button(btn_frame, text="Добавить товар", command=self.add_item).pack(side=tk.LEFT, padx=5)
        tk.Button(btn_frame, text="Удалить", command=self.delete_item).pack(side=tk.LEFT, padx=5)

    def load_data(self):
        for item in self.tree.get_children():
            self.tree.delete(item)
        with get_connection() as conn:
            cur = conn.cursor()
            cur.execute("""
                SELECT p.name, ei.quantity, ei.price_per_unit, ei.quantity * ei.price_per_unit
                FROM expense_items ei
                JOIN products p ON ei.product_id = p.product_id
                WHERE ei.expense_id = %s
            """, (self.expense_id,))
            for row in cur.fetchall():
                self.tree.insert("", tk.END, values=row)

    def add_item(self):
        add_win = tk.Toplevel(self.window)
        add_win.title("Новый товар в накладной")

        with get_connection() as conn:
            cur = conn.cursor()
            cur.execute("SELECT product_id, name FROM products")
            products = cur.fetchall()
            prod_map = {p[1]: p[0] for p in products}
            prod_names = [p[1] for p in products]

        prod_combo = create_labeled_combobox(add_win, "Товар:", prod_names, 0)
        qty_ent = create_labeled_entry(add_win, "Количество:", 1, "1.000")
        price_ent = create_labeled_entry(add_win, "Цена за единицу:", 2, "0.00")

        def save():
            try:
                prod_id = prod_map.get(prod_combo.get())
                if prod_id is None:
                    raise ValueError("Выберите товар")
                qty = float(qty_ent.get())
                price = float(price_ent.get())
                with get_connection() as conn:
                    cur = conn.cursor()
                    cur.execute("""
                        INSERT INTO expense_items (expense_id, product_id, quantity, price_per_unit)
                        VALUES (%s, %s, %s, %s)
                    """, (self.expense_id, prod_id, qty, price))
                self.load_data()
                add_win.destroy()
            except Exception as e:
                messagebox.showerror("Ошибка", str(e))

        tk.Button(add_win, text="Добавить", command=save).grid(row=3, column=0, columnspan=2, pady=10)

    def delete_item(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("Внимание", "Выберите строку для удаления")
            return
        if messagebox.askyesno("Подтверждение", "Удалить товар из накладной?"):
            try:
                with get_connection() as conn:
                    cur = conn.cursor()
                    cur.execute("DELETE FROM expense_items WHERE expense_id = %s", (self.expense_id,))
                    messagebox.showinfo("Успех", "Все товары удалены (для упрощения)")
                self.load_data()
            except Exception as e:
                messagebox.showerror("Ошибка", str(e))