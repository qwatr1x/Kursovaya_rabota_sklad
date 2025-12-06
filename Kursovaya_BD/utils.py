import tkinter as tk
from tkinter import ttk
from datetime import datetime

def get_combobox_id_by_text(combo_map, text):
    """Возвращает ID по отображаемому тексту из словаря {text: id}"""
    return combo_map.get(text, None)

def validate_date(date_text):
    try:
        datetime.strptime(date_text, '%Y-%m-%d')
        return True
    except ValueError:
        return False

def create_labeled_combobox(parent, label_text, values, row):
    tk.Label(parent, text=label_text).grid(row=row, column=0, sticky='w', padx=5, pady=2)
    combo = ttk.Combobox(parent, state="readonly", values=values)
    combo.grid(row=row, column=1, padx=5, pady=2, sticky='ew')
    return combo

def create_labeled_entry(parent, label_text, row, default=""):
    tk.Label(parent, text=label_text).grid(row=row, column=0, sticky='w', padx=5, pady=2)
    entry = tk.Entry(parent)
    entry.grid(row=row, column=1, padx=5, pady=2, sticky='ew')
    if default:
        entry.insert(0, default)
    return entry