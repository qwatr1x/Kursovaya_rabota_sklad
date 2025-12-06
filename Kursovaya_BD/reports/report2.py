import tkinter as tk
from tkinter import ttk, messagebox
from db import get_connection

def show_stock_report(parent):
    param_win = tk.Toplevel(parent)
    param_win.title("Параметры отчёта: Остатки на складах")
    param_win.geometry("400x250")
    param_win.resizable(False, False)

    # === ФИЛЬТРЫ ===
    tk.Label(param_win, text="Фильтры", font=("Arial", 10, "bold")).grid(row=0, column=0, columnspan=2, pady=(10,5))

    # Склад
    tk.Label(param_win, text="Склад:").grid(row=1, column=0, sticky='w', padx=10, pady=2)
    wh_combo = ttk.Combobox(param_win, state="readonly")
    wh_combo.grid(row=1, column=1, padx=10, pady=2, sticky='ew')
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT name FROM warehouses ORDER BY name")
        wh_combo['values'] = ["(все склады)"] + [r[0] for r in cur.fetchall()]
        wh_combo.set("(все склады)")

    # Товар
    tk.Label(param_win, text="Товар:").grid(row=2, column=0, sticky='w', padx=10, pady=2)
    prod_combo = ttk.Combobox(param_win, state="readonly")
    prod_combo.grid(row=2, column=1, padx=10, pady=2, sticky='ew')
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT name FROM products ORDER BY name")
        prod_combo['values'] = ["(все товары)"] + [r[0] for r in cur.fetchall()]
        prod_combo.set("(все товары)")

    # === СОРТИРОВКА ===
    tk.Label(param_win, text="Сортировка", font=("Arial", 10, "bold")).grid(row=3, column=0, columnspan=2, pady=(10,5))

    sort_by_var = tk.StringVar(value="current_balance")
    tk.Label(param_win, text="Сортировать по:").grid(row=4, column=0, sticky='w', padx=10, pady=2)
    sort_combo = ttk.Combobox(param_win, state="readonly", textvariable=sort_by_var)
    sort_combo['values'] = ["Остатку", "Названию товара", "Приходу", "Расходу"]
    sort_combo.grid(row=4, column=1, padx=10, pady=2, sticky='ew')
    sort_combo.set("Остатку")

    sort_order_var = tk.StringVar(value="DESC")
    tk.Radiobutton(param_win, text="По убыванию", variable=sort_order_var, value="DESC").grid(row=5, column=0, sticky='w', padx=10)
    tk.Radiobutton(param_win, text="По возрастанию", variable=sort_order_var, value="ASC").grid(row=5, column=1, sticky='w')

    def on_generate():
        filters = {
            'warehouse': wh_combo.get() if wh_combo.get() != "(все склады)" else None,
            'product': prod_combo.get() if prod_combo.get() != "(все товары)" else None
        }
        sort_map = {
            "Остатку": "sb.current_balance",
            "Названию товара": "p.name",
            "Приходу": "sb.total_received",
            "Расходу": "sb.total_expensed"
        }
        sort_field = sort_map[sort_combo.get()]
        sort_order = sort_order_var.get()
        param_win.destroy()
        generate_stock_report(parent, filters, sort_field, sort_order)

    tk.Button(param_win, text="Сформировать отчёт", command=on_generate, bg="#4CAF50", fg="white").grid(
        row=6, column=0, columnspan=2, pady=20, ipadx=10
    )
    param_win.grid_columnconfigure(1, weight=1)


def generate_stock_report(parent, filters, sort_field, sort_order):
    report_win = tk.Toplevel(parent)
    report_win.title("Отчёт: Остатки на складах")
    report_win.geometry("800x500")

    tree = ttk.Treeview(report_win, columns=("wh","prod","received","expensed","balance"), show="headings")
    for col, txt in [("wh","Склад"),("prod","Товар"),("received","Приход"),("expensed","Расход"),("balance","Остаток")]:
        tree.heading(col, text=txt)
        tree.column(col, width=120)
    tree.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

    query = """
        SELECT 
            w.name,
            p.name,
            sb.total_received,
            sb.total_expensed,
            sb.current_balance
        FROM stock_balance sb
        JOIN warehouses w ON sb.warehouse_id = w.warehouse_id
        JOIN products p ON sb.product_id = p.product_id
        WHERE sb.current_balance > 0
    """
    params = {}

    if filters['warehouse']:
        query += " AND w.name = %(warehouse)s"
        params['warehouse'] = filters['warehouse']

    if filters['product']:
        query += " AND p.name = %(product)s"
        params['product'] = filters['product']

    query += f" ORDER BY {sort_field} {sort_order}"

    total_balance = 0
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        rows = cur.fetchall()

        for row in rows:
            tree.insert("", tk.END, values=row)
            total_balance += row[4]

    tree.insert("", tk.END, values=("", "ИТОГО ", "", "", total_balance), tags=('grand_total',))
    tree.tag_configure('grand_total', background='#a0f0a0', font=('Arial', 10, 'bold'))

    tk.Button(report_win, text="Закрыть", command=report_win.destroy).pack(pady=5)