import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime
from db import get_connection

def show_movement_report(parent):
    param_win = tk.Toplevel(parent)
    param_win.title("Параметры отчёта: Движение товаров")
    param_win.geometry("450x350")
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
        wh_combo['values'] = ["(все)"] + [r[0] for r in cur.fetchall()]
        wh_combo.set("(все)")

    # Тип операции
    tk.Label(param_win, text="Тип операции:").grid(row=2, column=0, sticky='w', padx=10, pady=2)
    op_combo = ttk.Combobox(param_win, state="readonly", values=["(все)", "приход", "расход"])
    op_combo.grid(row=2, column=1, padx=10, pady=2, sticky='ew')
    op_combo.set("(все)")

    # Товар
    tk.Label(param_win, text="Товар:").grid(row=3, column=0, sticky='w', padx=10, pady=2)
    prod_combo = ttk.Combobox(param_win, state="readonly")
    prod_combo.grid(row=3, column=1, padx=10, pady=2, sticky='ew')
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT name FROM products ORDER BY name")
        prod_combo['values'] = ["(все)"] + [r[0] for r in cur.fetchall()]
        prod_combo.set("(все)")

    # Дата с / по
    tk.Label(param_win, text="Дата с (ГГГГ-ММ-ДД):").grid(row=4, column=0, sticky='w', padx=10, pady=2)
    date_from = tk.Entry(param_win)
    date_from.grid(row=4, column=1, padx=10, pady=2, sticky='ew')
    date_from.insert(0, "2025-01-01")

    tk.Label(param_win, text="Дата по (ГГГГ-ММ-ДД):").grid(row=5, column=0, sticky='w', padx=10, pady=2)
    date_to = tk.Entry(param_win)
    date_to.grid(row=5, column=1, padx=10, pady=2, sticky='ew')
    date_to.insert(0, "2025-12-31")

    # === СОРТИРОВКА ===
    tk.Label(param_win, text="Сортировка", font=("Arial", 10, "bold")).grid(row=6, column=0, columnspan=2, pady=(15,5))

    sort_by_var = tk.StringVar(value="operation_date")
    tk.Label(param_win, text="Сортировать по:").grid(row=7, column=0, sticky='w', padx=10, pady=2)
    sort_combo = ttk.Combobox(param_win, state="readonly", textvariable=sort_by_var)
    sort_combo['values'] = ["Дата", "Товар", "Тип операции", "Сумма"]
    sort_combo.grid(row=7, column=1, padx=10, pady=2, sticky='ew')
    sort_combo.set("Дата")

    sort_order_var = tk.StringVar(value="ASC")
    tk.Radiobutton(param_win, text="По возрастанию", variable=sort_order_var, value="ASC").grid(row=8, column=0, sticky='w', padx=10)
    tk.Radiobutton(param_win, text="По убыванию", variable=sort_order_var, value="DESC").grid(row=8, column=1, sticky='w')

    def on_generate():
        # Валидация дат
        d1, d2 = date_from.get().strip(), date_to.get().strip()
        try:
            datetime.strptime(d1, "%Y-%m-%d")
            datetime.strptime(d2, "%Y-%m-%d")
        except ValueError:
            messagebox.showerror("Ошибка", "Неверный формат даты. Используйте ГГГГ-ММ-ДД.")
            return

        # Сбор фильтров
        filters = {
            'warehouse': wh_combo.get() if wh_combo.get() != "(все)" else None,
            'operation': op_combo.get() if op_combo.get() != "(все)" else None,
            'product': prod_combo.get() if prod_combo.get() != "(все)" else None,
            'date_from': d1,
            'date_to': d2
        }

        # Определение поля сортировки
        sort_map = {
            "Дата": "operation_date",
            "Товар": "product_name",
            "Тип операции": "operation_type",
            "Сумма": "total_amount"
        }
        sort_field = sort_map[sort_combo.get()]
        sort_order = sort_order_var.get()

        param_win.destroy()

        # Сформировать отчёт
        generate_report(parent, filters, sort_field, sort_order)

    tk.Button(param_win, text="Сформировать отчёт", command=on_generate, bg="#4CAF50", fg="white").grid(
        row=9, column=0, columnspan=2, pady=20, ipadx=10
    )

    param_win.grid_columnconfigure(1, weight=1)


def generate_report(parent, filters, sort_field, sort_order):
    report_win = tk.Toplevel(parent)
    report_win.title("Отчёт: Движение товаров")
    report_win.geometry("950x500")

    tree = ttk.Treeview(report_win, columns=("op","date","wh","prod","qty","price","sum"), show="headings")
    for col, txt in [
        ("op","Операция"),
        ("date","Дата"),
        ("wh","Склад"),
        ("prod","Товар"),
        ("qty","Кол-во"),
        ("price","Цена/ед"),
        ("sum","Сумма")
    ]:
        tree.heading(col, text=txt)
        tree.column(col, width=100)
    tree.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

    base_query = """
        SELECT 
            operation_type,
            operation_date,
            warehouse_name,
            product_name,
            quantity,
            price_per_unit,
            total_amount
        FROM product_movements
        WHERE operation_date::date BETWEEN %(date_from)s AND %(date_to)s
    """
    params = {
        'date_from': filters['date_from'],
        'date_to': filters['date_to']
    }

    if filters['warehouse']:
        base_query += " AND warehouse_name = %(warehouse)s"
        params['warehouse'] = filters['warehouse']

    if filters['operation']:
        base_query += " AND operation_type = %(operation)s"
        params['operation'] = filters['operation']

    if filters['product']:
        base_query += " AND product_name = %(product)s"
        params['product'] = filters['product']

    base_query += f" ORDER BY {sort_field} {sort_order}"

    total_in = 0
    total_out = 0
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute(base_query, params)
        rows = cur.fetchall()

        for row in rows:
            tree.insert("", tk.END, values=row)
            if row[0] == 'приход':
                total_in += row[6]
            else:
                total_out += row[6]

    tree.insert("", tk.END, values=("", "", "", "ИТОГО ПРИХОД", "", "", total_in), tags=('total_in',))
    tree.insert("", tk.END, values=("", "", "", "ИТОГО РАСХОД", "", "", total_out), tags=('total_out',))
    tree.tag_configure('total_in', background='#d0f0d0', font=('Arial', 10, 'bold'))
    tree.tag_configure('total_out', background='#f0d0d0', font=('Arial', 10, 'bold'))

    tk.Button(report_win, text="Закрыть", command=report_win.destroy).pack(pady=5)