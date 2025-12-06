# tables/base_table.py
import tkinter as tk
from tkinter import ttk, messagebox
from psycopg2 import sql
from db import get_connection

class BaseTableForm:
    def __init__(self, parent, title, table_name, columns, primary_key):
        self.parent = parent
        self.title = title
        self.table_name = table_name
        self.columns = columns  # [(db_name, display_name, editable)]
        self.pk = primary_key
        self.filters = {}
        self.sort_column = None
        self.sort_desc = False
        self.records = []
        self.column_map = {disp: db for db, disp, _ in columns}  # для сортировки по display

        self.window = tk.Toplevel(parent)
        self.window.title(title)
        self.window.geometry("1200x600")

        self.create_widgets()
        self.load_data()

    def create_widgets(self):
        toolbar = tk.Frame(self.window)
        toolbar.pack(fill=tk.X, padx=5, pady=5)

        tk.Button(toolbar, text="Добавить", command=self.add_record).pack(side=tk.LEFT, padx=2)
        tk.Button(toolbar, text="Изменить", command=self.edit_record).pack(side=tk.LEFT, padx=2)
        tk.Button(toolbar, text="Удалить", command=self.delete_record).pack(side=tk.LEFT, padx=2)
        tk.Button(toolbar, text="Поиск", command=self.open_search).pack(side=tk.LEFT, padx=2)
        tk.Button(toolbar, text="Фильтр", command=self.open_filter).pack(side=tk.LEFT, padx=2)
        tk.Button(toolbar, text="Сортировка", command=self.open_sort).pack(side=tk.LEFT, padx=2)

        frame = tk.Frame(self.window)
        frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        display_cols = [disp for _, disp, _ in self.columns]
        self.tree = ttk.Treeview(frame, columns=display_cols, show="headings")
        for disp in display_cols:
            self.tree.heading(disp, text=disp,
                              command=lambda d=disp: self.sort_by(d))
        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        scrollbar = ttk.Scrollbar(frame, orient="vertical", command=self.tree.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.tree.configure(yscroll=scrollbar.set)

        nav = tk.Frame(self.window)
        nav.pack(fill=tk.X, padx=5, pady=5)
        tk.Button(nav, text="<<", command=self.go_first).pack(side=tk.LEFT)
        tk.Button(nav, text="<", command=self.go_prev).pack(side=tk.LEFT)
        tk.Button(nav, text=">", command=self.go_next).pack(side=tk.LEFT)
        tk.Button(nav, text=">>", command=self.go_last).pack(side=tk.LEFT)
        self.status_label = tk.Label(nav, text="")
        self.status_label.pack(side=tk.RIGHT)

        self.tree.bind("<<TreeviewSelect>>", self.on_select)

    def on_select(self, event):
        pass  # можно использовать для обновления индекса

    def load_data(self):
        for item in self.tree.get_children():
            self.tree.delete(item)
        self.records.clear()

        with get_connection() as conn:
            cur = conn.cursor()
            cols = [sql.Identifier(col[0]) for col in self.columns]
            query = sql.SQL("SELECT {} FROM {}").format(
                sql.SQL(', ').join(cols),
                sql.Identifier(self.table_name)
            )

            conditions = []
            values = []
            for field, value in self.filters.items():
                if value != "":
                    conditions.append(sql.SQL("{} ILIKE %s").format(sql.Identifier(field)))
                    values.append(f"%{value}%")
            if conditions:
                query += sql.SQL(" WHERE ") + sql.SQL(" AND ").join(conditions)

            if self.sort_column:
                db_col = self.column_map.get(self.sort_column, self.sort_column)
                query += sql.SQL(" ORDER BY {} {}").format(
                    sql.Identifier(db_col),
                    sql.SQL("DESC" if self.sort_desc else "ASC")
                )

            cur.execute(query, values)
            self.records = cur.fetchall()

        for row in self.records:
            self.tree.insert("", tk.END, values=row)
        self.update_status()

    def update_status(self):
        total = len(self.records)
        sel = self.tree.selection()
        if sel:
            index = self.tree.index(sel[0])
            self.status_label.config(text=f"Запись: {index + 1} из {total}")
        else:
            self.status_label.config(text=f"Всего: {total}")

    def sort_by(self, display_col):
        if self.sort_column == display_col:
            self.sort_desc = not self.sort_desc
        else:
            self.sort_column = display_col
            self.sort_desc = False
        self.load_data()

    def add_record(self):
        messagebox.showinfo("Инфо", "Добавление не реализовано для этой таблицы")

    def edit_record(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("Внимание", "Выберите запись для редактирования")
            return
        values = self.tree.item(selected[0])['values']
        pk_value = values[0]  # предполагаем, что PK — первое поле
        self.open_edit_form(pk_value, values)

    def delete_record(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("Внимание", "Выберите запись для удаления")
            return
        pk_value = self.tree.item(selected[0])['values'][0]
        if messagebox.askyesno("Подтверждение", "Удалить запись?"):
            try:
                with get_connection() as conn:
                    cur = conn.cursor()
                    cur.execute(sql.SQL("DELETE FROM {} WHERE {} = %s").format(
                        sql.Identifier(self.table_name),
                        sql.Identifier(self.pk)
                    ), (pk_value,))
                self.load_data()
            except Exception as e:
                messagebox.showerror("Ошибка", str(e))

    def open_search(self):
        self.open_filter(single=True)

    def open_filter(self, single=False):
        filter_win = tk.Toplevel(self.window)
        filter_win.title("Фильтр")
        tk.Label(filter_win, text="Оставьте поле пустым — фильтр не применяется").pack(pady=5)
        entries = {}
        cols_to_show = self.columns if not single else [self.columns[0]]
        for col in cols_to_show:
            frame = tk.Frame(filter_win)
            frame.pack(fill=tk.X, padx=10, pady=2)
            tk.Label(frame, text=col[1], width=15, anchor="w").pack(side=tk.LEFT)
            ent = tk.Entry(frame)
            ent.pack(side=tk.RIGHT, fill=tk.X, expand=True)
            entries[col[0]] = ent

        def apply():
            self.filters = {k: v.get().strip() for k, v in entries.items()}
            self.load_data()
            filter_win.destroy()

        tk.Button(filter_win, text="Применить", command=apply).pack(pady=10)

    def open_sort(self):
        sort_win = tk.Toplevel(self.window)
        sort_win.title("Сортировка")
        var = tk.StringVar(value=self.sort_column or self.columns[0][1])
        for col in self.columns:
            tk.Radiobutton(sort_win, text=col[1], variable=var, value=col[1]).pack(anchor="w")
        desc_var = tk.BooleanVar(value=self.sort_desc)
        tk.Checkbutton(sort_win, text="По убыванию", variable=desc_var).pack()
        def apply_sort():
            self.sort_column = var.get()
            self.sort_desc = desc_var.get()
            self.load_data()
            sort_win.destroy()
        tk.Button(sort_win, text="Применить", command=apply_sort).pack(pady=10)

    def go_first(self):
        self.select_by_index(0)

    def go_last(self):
        self.select_by_index(len(self.records) - 1)

    def go_prev(self):
        sel = self.tree.selection()
        if sel:
            idx = self.tree.index(sel[0])
            if idx > 0:
                self.select_by_index(idx - 1)

    def go_next(self):
        sel = self.tree.selection()
        if sel:
            idx = self.tree.index(sel[0])
            if idx < len(self.records) - 1:
                self.select_by_index(idx + 1)

    def select_by_index(self, idx):
        if 0 <= idx < len(self.records):
            children = self.tree.get_children()
            if children:
                self.tree.selection_set(children[idx])
                self.tree.see(children[idx])
                self.update_status()

    def open_edit_form(self, pk_value, current_values):
        edit_win = tk.Toplevel(self.window)
        edit_win.title("Редактировать запись")
        entries = {}
        for i, (db_name, disp_name, editable) in enumerate(self.columns):
            if not editable:
                continue
            frame = tk.Frame(edit_win)
            frame.pack(fill=tk.X, padx=10, pady=2)
            tk.Label(frame, text=disp_name, width=15, anchor="w").pack(side=tk.LEFT)
            ent = tk.Entry(frame)
            ent.insert(0, str(current_values[i]))
            ent.pack(side=tk.RIGHT, fill=tk.X, expand=True)
            entries[db_name] = ent

        def save():
            try:
                with get_connection() as conn:
                    cur = conn.cursor()
                    set_clause = sql.SQL(', ').join(
                        sql.SQL("{} = %s").format(sql.Identifier(k)) for k in entries.keys()
                    )
                    values = list(entries.values())
                    query = sql.SQL("UPDATE {} SET {} WHERE {} = %s").format(
                        sql.Identifier(self.table_name),
                        set_clause,
                        sql.Identifier(self.pk)
                    )
                    cur.execute(query, [v.get() for v in values] + [pk_value])
                self.load_data()
                edit_win.destroy()
            except Exception as e:
                messagebox.showerror("Ошибка", str(e))

        tk.Button(edit_win, text="Сохранить", command=save).pack(pady=10)