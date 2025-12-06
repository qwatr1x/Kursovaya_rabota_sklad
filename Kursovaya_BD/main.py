import tkinter as tk
from tables.warehouses import WarehouseForm
from tables.positions import PositionForm
from tables.staff import StaffForm
from tables.products import ProductForm
from tables.expenses import ExpenseForm
from tables.receipts import ReceiptForm
from reports.report1 import show_movement_report
from reports.report2 import show_stock_report
from reports.report3 import show_staff_report

class MainApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Складской учёт — Курсовая работа")
        self.root.geometry("600x600")

        title = tk.Label(root, text="Система складского учёта", font=("Arial", 16, "bold"))
        title.pack(pady=20)

        btn_frame = tk.Frame(root)
        btn_frame.pack(pady=10)

        tk.Button(btn_frame, text="Склады", width=25, command=lambda: WarehouseForm(root)).pack(pady=2)
        tk.Button(btn_frame, text="Должности", width=25, command=lambda: PositionForm(root)).pack(pady=2)
        tk.Button(btn_frame, text="Персонал", width=25, command=lambda: StaffForm(root)).pack(pady=2)
        tk.Button(btn_frame, text="Товары", width=25, command=lambda: ProductForm(root)).pack(pady=2)
        tk.Button(btn_frame, text="Приходные накладные", width=25, command=lambda: ReceiptForm(root)).pack(pady=2)
        tk.Button(btn_frame, text="Расходные накладные", width=25, command=lambda: ExpenseForm(root)).pack(pady=2)

        tk.Label(root, text="Отчёты", font=("Arial", 12, "underline")).pack(pady=(30,5))
        tk.Button(root, text="Движение товаров", width=25, command=lambda: show_movement_report(root)).pack(pady=2)
        tk.Button(root, text="Остатки на складах", width=25, command=lambda: show_stock_report(root)).pack(pady=2)
        tk.Button(root, text="Персонал по складам", width=25, command=lambda: show_staff_report(root)).pack(pady=2)

if __name__ == "__main__":
    root = tk.Tk()
    app = MainApp(root)
    root.mainloop()