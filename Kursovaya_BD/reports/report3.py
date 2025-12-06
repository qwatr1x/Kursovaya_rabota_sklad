import tkinter as tk
from tkinter import ttk, messagebox
from db import get_connection

def show_staff_report(parent):
    param_win = tk.Toplevel(parent)
    param_win.title("Параметры отчёта: Персонал по складам")
    param_win.geometry("400x220")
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

    # Должность
    tk.Label(param_win, text="Должность:").grid(row=2, column=0, sticky='w', padx=10, pady=2)
    pos_combo = ttk.Combobox(param_win, state="readonly")
    pos_combo.grid(row=2, column=1, padx=10, pady=2, sticky='ew')
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT title FROM positions ORDER BY title")
        pos_combo['values'] = ["(все должности)"] + [r[0] for r in cur.fetchall()]
        pos_combo.set("(все должности)")

    # === СОРТИРОВКА ===
    tk.Label(param_win, text="Сортировка", font=("Arial", 10, "bold")).grid(row=3, column=0, columnspan=2, pady=(10,5))

    sort_by_var = tk.StringVar(value="count")
    tk.Label(param_win, text="Сортировать по:").grid(row=4, column=0, sticky='w', padx=10, pady=2)
    sort_combo = ttk.Combobox(param_win, state="readonly", textvariable=sort_by_var)
    sort_combo['values'] = ["Количеству", "Складу", "Должности"]
    sort_combo.grid(row=4, column=1, padx=10, pady=2, sticky='ew')
    sort_combo.set("Количеству")

    sort_order_var = tk.StringVar(value="DESC")
    tk.Radiobutton(param_win, text="По убыванию", variable=sort_order_var, value="DESC").grid(row=5, column=0, sticky='w', padx=10)
    tk.Radiobutton(param_win, text="По возрастанию", variable=sort_order_var, value="ASC").grid(row=5, column=1, sticky='w')

    def on_generate():
        filters = {
            'warehouse': wh_combo.get() if wh_combo.get() != "(все склады)" else None,
            'position': pos_combo.get() if pos_combo.get() != "(все должности)" else None
        }
        sort_map = {
            "Количеству": "count",
            "Складу": "warehouse_name",
            "Должности": "position_title"
        }
        sort_field = sort_map[sort_combo.get()]
        sort_order = sort_order_var.get()
        param_win.destroy()
        generate_staff_report(parent, filters, sort_field, sort_order)

    tk.Button(param_win, text="Сформировать отчёт", command=on_generate, bg="#4CAF50", fg="white").grid(
        row=6, column=0, columnspan=2, pady=20, ipadx=10
    )
    param_win.grid_columnconfigure(1, weight=1)


def generate_staff_report(parent, filters, sort_field, sort_order):
    report_win = tk.Toplevel(parent)
    report_win.title("Отчёт: Персонал по складам")
    report_win.geometry("600x500")

    tree = ttk.Treeview(report_win, columns=("wh","pos","count"), show="headings")
    for col, txt in [("wh","Склад"),("pos","Должность"),("count","Кол-во")]:
        tree.heading(col, text=txt)
        tree.column(col, width=150)
    tree.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

    # Запрос с группировкой
    query = """
        SELECT 
            w.name AS warehouse_name,
            p.title AS position_title,
            COUNT(s.staff_id) AS count
        FROM staff s
        JOIN warehouses w ON s.warehouse_id = w.warehouse_id
        JOIN positions p ON s.position_id = p.position_id
    """
    conditions = []
    params = {}

    if filters['warehouse']:
        conditions.append("w.name = %(warehouse)s")
        params['warehouse'] = filters['warehouse']

    if filters['position']:
        conditions.append("p.title = %(position)s")
        params['position'] = filters['position']

    if conditions:
        query += " WHERE " + " AND ".join(conditions)

    query += " GROUP BY w.name, p.title"

    # Сортировка — особый случай: COUNT не в SELECT как имя
    if sort_field == "count":
        query += f" ORDER BY count {sort_order}"
    else:
        query += f" ORDER BY {sort_field} {sort_order}"

    grand_total = 0
    current_wh = None
    wh_total = 0

    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        rows = cur.fetchall()

        for wh, pos, cnt in rows:
            if current_wh != wh:
                if current_wh is not None:
                    tree.insert("", tk.END, values=(current_wh, "Итого по складу", wh_total), tags=('wh_total',))
                current_wh = wh
                wh_total = 0
            tree.insert("", tk.END, values=(wh, pos, cnt))
            wh_total += cnt
            grand_total += cnt

        if current_wh is not None:
            tree.insert("", tk.END, values=(current_wh, "Итого по складу", wh_total), tags=('wh_total',))
        tree.insert("", tk.END, values=("ВСЕГО", "", grand_total), tags=('grand_total',))

    tree.tag_configure('wh_total', background='#f0f0a0', font=('Arial', 9, 'bold'))
    tree.tag_configure('grand_total', background='#a0f0a0', font=('Arial', 10, 'bold'))

    tk.Button(report_win, text="Закрыть", command=report_win.destroy).pack(pady=5)