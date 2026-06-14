import csv
import os
import threading
from collections import defaultdict
from dataclasses import dataclass, fields
from datetime import datetime, date
from tkinter import Tk, Toplevel, StringVar, messagebox, ttk, Canvas
from typing import List, Optional
import matplotlib
matplotlib.use("TkAgg")
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure

try:
    from tkcalendar import DateEntry
    DATE_PICKER_AVAILABLE = True
except ImportError:
    DATE_PICKER_AVAILABLE = False

@dataclass
class Expense:
    amount: float
    category: str
    description: str
    date: str

    def __post_init__(self):
        if self.amount <= 0:
            raise ValueError("Amount must be positive.")
        if not self.category.strip():
            raise ValueError("Category cannot be empty.")
        try:
            datetime.strptime(self.date, "%Y-%m-%d")
        except ValueError:
            raise ValueError("Date must be YYYY-MM-DD.")

CSV_FILE = "expenses.csv"
FIELDNAMES = [f.name for f in fields(Expense)]

def load_expenses() -> List[Expense]:
    if not os.path.exists(CSV_FILE):
        with open(CSV_FILE, "w", newline="", encoding="utf-8") as f:
            csv.DictWriter(f, fieldnames=FIELDNAMES).writeheader()
        return []
    expenses = []
    with open(CSV_FILE, "r", newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            try:
                row["amount"] = float(row["amount"])
                expenses.append(Expense(**row))
            except (ValueError, TypeError):
                pass
    return expenses

def save_expenses(expenses: List[Expense]) -> None:
    with open(CSV_FILE, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDNAMES)
        writer.writeheader()
        for exp in expenses:
            writer.writerow({
                "amount": exp.amount,
                "category": exp.category,
                "description": exp.description,
                "date": exp.date,
            })

class ExpenseTrackerApp:
    def __init__(self, root: Tk):
        self.root = root
        self.root.title("Personal Expense Tracker")
        self.root.geometry("1000x650")
        self.root.configure(bg="#f0f0f0")

        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TButton", padding=6, font=("Segoe UI", 9))
        style.configure("TLabel", font=("Segoe UI", 9))
        style.configure("Treeview.Heading", font=("Segoe UI", 9, "bold"))
        style.configure("Treeview", font=("Segoe UI", 9), rowheight=22)
        style.configure("Status.TLabel", font=("Segoe UI", 8), background="#e0e0e0")
        style.configure("TFrame", background="#f0f0f0")

        if not DATE_PICKER_AVAILABLE:
            messagebox.showwarning(
                "Optional Feature Missing",
                "tkcalendar is not installed. Date entry will use text fields.\n"
                "Install with: pip install tkcalendar"
            )

        self.expenses: List[Expense] = load_expenses()
        self._create_widgets()
        self._refresh_table()
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

    def _create_widgets(self):
        menubar = ttk.Frame(self.root, padding=5)
        menubar.pack(side="top", fill="x")

        ttk.Button(menubar, text="Add Expense", command=self._add_expense).pack(side="left", padx=3)
        ttk.Button(menubar, text="Filter by Category", command=self._filter_category_dialog).pack(side="left", padx=3)
        ttk.Button(menubar, text="Filter by Date Range", command=self._filter_date_range_dialog).pack(side="left", padx=3)
        ttk.Button(menubar, text="Monthly Summary", command=self._monthly_summary_dialog).pack(side="left", padx=3)
        ttk.Button(menubar, text="Pie Chart", command=self._show_pie_chart_thread).pack(side="left", padx=3)
        ttk.Button(menubar, text="Show All", command=self._show_all).pack(side="left", padx=3)

        ttk.Label(self.root, text="Expense Records", font=("Segoe UI", 10, "bold"),
                  background="#f0f0f0").pack(pady=(10, 0))

        table_frame = ttk.Frame(self.root)
        table_frame.pack(fill="both", expand=True, padx=10, pady=10)

        columns = ("amount", "category", "description", "date")
        self.tree = ttk.Treeview(table_frame, columns=columns, show="headings", selectmode="browse")
        self.tree.heading("amount", text="Amount")
        self.tree.heading("category", text="Category")
        self.tree.heading("description", text="Description")
        self.tree.heading("date", text="Date")
        self.tree.column("amount", width=120, anchor="center")
        self.tree.column("category", width=140, anchor="center")
        self.tree.column("description", width=400)
        self.tree.column("date", width=120, anchor="center")

        scrollbar = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)

        self.tree.grid(row=0, column=0, sticky="nsew")
        scrollbar.grid(row=0, column=1, sticky="ns")
        table_frame.rowconfigure(0, weight=1)
        table_frame.columnconfigure(0, weight=1)

        self.status_var = StringVar(value="Ready")
        status_bar = ttk.Label(self.root, textvariable=self.status_var, relief="sunken",
                               anchor="w", style="Status.TLabel", padding=5)
        status_bar.pack(fill="x", side="bottom")

    def _refresh_table(self, expense_list: Optional[List[Expense]] = None):
        if expense_list is None:
            expense_list = self.expenses
        self.tree.delete(*self.tree.get_children())
        for exp in expense_list:
            self.tree.insert("", "end", values=(f"₹{exp.amount:.2f}", exp.category, exp.description, exp.date))
        self.status_var.set(f"Showing {len(expense_list)} expense(s)")

    def _show_all(self):
        self._refresh_table()

    def _add_expense(self):
        dialog = Toplevel(self.root)
        dialog.title("Add Expense")
        dialog.geometry("400x280")
        dialog.configure(bg="#fafafa")
        dialog.grab_set()

        main_frame = ttk.Frame(dialog, padding=20)
        main_frame.pack(fill="both", expand=True)

        ttk.Label(main_frame, text="Amount:").grid(row=0, column=0, padx=5, pady=8, sticky="e")
        amount_var = StringVar()
        ttk.Entry(main_frame, textvariable=amount_var, width=20).grid(row=0, column=1, padx=5, pady=8)

        ttk.Label(main_frame, text="Category:").grid(row=1, column=0, padx=5, pady=8, sticky="e")
        category_var = StringVar()
        ttk.Entry(main_frame, textvariable=category_var, width=20).grid(row=1, column=1, padx=5, pady=8)

        ttk.Label(main_frame, text="Description:").grid(row=2, column=0, padx=5, pady=8, sticky="e")
        desc_var = StringVar()
        ttk.Entry(main_frame, textvariable=desc_var, width=20).grid(row=2, column=1, padx=5, pady=8)

        ttk.Label(main_frame, text="Date:").grid(row=3, column=0, padx=5, pady=8, sticky="e")
        if DATE_PICKER_AVAILABLE:
            cal = DateEntry(main_frame, width=18, background='darkblue', foreground='white',
                            date_pattern='yyyy-mm-dd')
            cal.grid(row=3, column=1, padx=5, pady=8)
        else:
            date_var = StringVar(value=date.today().isoformat())
            ttk.Entry(main_frame, textvariable=date_var, width=20).grid(row=3, column=1, padx=5, pady=8)

        btn_frame = ttk.Frame(dialog, padding=10)
        btn_frame.pack(fill="x", side="bottom")

        def save():
            try:
                amt = float(amount_var.get())
                cat = category_var.get().strip()
                desc = desc_var.get().strip()
                dt = cal.get() if DATE_PICKER_AVAILABLE else date_var.get()
                if not dt:
                    dt = date.today().isoformat()
                new_exp = Expense(amount=amt, category=cat, description=desc, date=dt)
                self.expenses.append(new_exp)
                threading.Thread(target=self._save_data, daemon=True).start()
                self._refresh_table()
                dialog.destroy()
            except ValueError as e:
                messagebox.showerror("Input Error", str(e))

        ttk.Button(btn_frame, text="Save", command=save).pack(side="left", padx=5, expand=True)
        ttk.Button(btn_frame, text="Cancel", command=dialog.destroy).pack(side="left", padx=5, expand=True)

    def _filter_category_dialog(self):
        win = Toplevel(self.root)
        win.title("Filter by Category")
        win.geometry("300x120")
        win.configure(bg="#fafafa")
        win.grab_set()

        main_frame = ttk.Frame(win, padding=15)
        main_frame.pack(fill="both", expand=True)

        ttk.Label(main_frame, text="Enter category:").grid(row=0, column=0, padx=5, pady=10, sticky="e")
        cat_var = StringVar()
        ttk.Entry(main_frame, textvariable=cat_var, width=18).grid(row=0, column=1, padx=5, pady=10)

        btn_frame = ttk.Frame(win, padding=10)
        btn_frame.pack(fill="x", side="bottom")

        def apply_filter():
            cat = cat_var.get().strip()
            if cat:
                cat = cat.lower()
                filtered = [e for e in self.expenses if e.category.lower() == cat]
                self._refresh_table(filtered)
                win.destroy()
            else:
                messagebox.showwarning("Empty", "Please enter a category.")

        ttk.Button(btn_frame, text="Apply", command=apply_filter).pack(side="left", padx=5, expand=True)
        ttk.Button(btn_frame, text="Cancel", command=win.destroy).pack(side="left", padx=5, expand=True)

    def _filter_date_range_dialog(self):
        win = Toplevel(self.root)
        win.title("Filter by Date Range")
        win.geometry("320x180")
        win.configure(bg="#fafafa")
        win.grab_set()

        main_frame = ttk.Frame(win, padding=15)
        main_frame.pack(fill="both", expand=True)

        ttk.Label(main_frame, text="Start Date:").grid(row=0, column=0, padx=10, pady=10, sticky="e")
        if DATE_PICKER_AVAILABLE:
            start_cal = DateEntry(main_frame, width=15, date_pattern='yyyy-mm-dd')
            start_cal.grid(row=0, column=1, padx=10, pady=10)
        else:
            start_var = StringVar(value=date.today().isoformat())
            ttk.Entry(main_frame, textvariable=start_var, width=18).grid(row=0, column=1, padx=10, pady=10)

        ttk.Label(main_frame, text="End Date:").grid(row=1, column=0, padx=10, pady=10, sticky="e")
        if DATE_PICKER_AVAILABLE:
            end_cal = DateEntry(main_frame, width=15, date_pattern='yyyy-mm-dd')
            end_cal.grid(row=1, column=1, padx=10, pady=10)
        else:
            end_var = StringVar(value=date.today().isoformat())
            ttk.Entry(main_frame, textvariable=end_var, width=18).grid(row=1, column=1, padx=10, pady=10)

        btn_frame = ttk.Frame(win, padding=10)
        btn_frame.pack(fill="x", side="bottom")

        def apply_filter():
            try:
                s = start_cal.get() if DATE_PICKER_AVAILABLE else start_var.get()
                e = end_cal.get() if DATE_PICKER_AVAILABLE else end_var.get()
                start_dt = datetime.strptime(s, "%Y-%m-%d").date()
                end_dt = datetime.strptime(e, "%Y-%m-%d").date()
                if start_dt > end_dt:
                    messagebox.showerror("Date Error", "Start date must be before end date.")
                    return
                filtered = [exp for exp in self.expenses
                            if start_dt <= datetime.strptime(exp.date, "%Y-%m-%d").date() <= end_dt]
                self._refresh_table(filtered)
                win.destroy()
            except ValueError:
                messagebox.showerror("Date Error", "Invalid date format.")

        ttk.Button(btn_frame, text="Apply Filter", command=apply_filter).pack(side="left", padx=5, expand=True)
        ttk.Button(btn_frame, text="Cancel", command=win.destroy).pack(side="left", padx=5, expand=True)

    def _month_select_dialog(self, title="Select Month"):
        win = Toplevel(self.root)
        win.title(title)
        win.geometry("280x160")
        win.configure(bg="#fafafa")
        win.grab_set()

        main_frame = ttk.Frame(win, padding=20)
        main_frame.pack(fill="both", expand=True)

        ttk.Label(main_frame, text="Year:").grid(row=0, column=0, padx=10, pady=10, sticky="e")
        years = list(range(2020, 2031))
        year_var = StringVar(value=str(date.today().year))
        ttk.Combobox(main_frame, textvariable=year_var, values=years, state="readonly", width=8).grid(row=0, column=1, padx=10, pady=10)

        ttk.Label(main_frame, text="Month:").grid(row=1, column=0, padx=10, pady=10, sticky="e")
        months = [f"{m:02d}" for m in range(1, 13)]
        month_var = StringVar(value=date.today().strftime("%m"))
        ttk.Combobox(main_frame, textvariable=month_var, values=months, state="readonly", width=8).grid(row=1, column=1, padx=10, pady=10)

        result = {"month_str": None}

        def set_month():
            result["month_str"] = f"{year_var.get()}-{month_var.get()}"
            win.destroy()

        btn_frame = ttk.Frame(win, padding=5)
        btn_frame.pack(fill="x", side="bottom")
        ttk.Button(btn_frame, text="OK", command=set_month).pack(side="left", padx=5, expand=True)
        ttk.Button(btn_frame, text="Cancel", command=win.destroy).pack(side="left", padx=5, expand=True)

        win.wait_window()
        return result["month_str"]

    def _monthly_summary_dialog(self):
        month = self._month_select_dialog("Monthly Summary")
        if not month:
            return

        monthly = [e for e in self.expenses if e.date.startswith(month)]
        if not monthly:
            messagebox.showinfo("No Data", f"No expenses in {month}.")
            return

        totals = defaultdict(float)
        for e in monthly:
            totals[e.category] += e.amount
        total = sum(totals.values())

        win = Toplevel(self.root)
        win.title(f"Summary for {month}")
        win.geometry("400x350")
        win.configure(bg="#fafafa")
        win.grab_set()

        main_frame = ttk.Frame(win, padding=15)
        main_frame.pack(fill="both", expand=True)

        header_frame = ttk.Frame(main_frame)
        header_frame.pack(fill="x", pady=(0, 5))
        ttk.Label(header_frame, text=f"Total Spending: ₹{total:.2f}",
                  font=("Segoe UI", 11, "bold")).pack(anchor="w")

        canvas = Canvas(main_frame, bg="#fafafa", highlightthickness=0)
        scrollbar = ttk.Scrollbar(main_frame, orient="vertical", command=canvas.yview)
        scrollable_frame = ttk.Frame(canvas)

        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)

        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        for cat, amt in sorted(totals.items(), key=lambda x: x[1], reverse=True):
            pct = (amt / total) * 100
            ttk.Label(scrollable_frame, text=f"{cat}:  ₹{amt:.2f} ({pct:.1f}%)",
                      font=("Segoe UI", 10)).pack(anchor="w", pady=2)

        btn_frame = ttk.Frame(win, padding=10)
        btn_frame.pack(fill="x", side="bottom")
        ttk.Button(btn_frame, text="OK", command=win.destroy).pack(side="left", padx=5, expand=True)
        ttk.Button(btn_frame, text="Cancel", command=win.destroy).pack(side="left", padx=5, expand=True)

    def _show_pie_chart_thread(self):
        month = self._month_select_dialog("Select Month for Pie Chart")
        if not month:
            return
        self.root.config(cursor="watch")
        self.status_var.set("Generating chart...")
        threading.Thread(target=self._generate_and_show_pie, args=(month,), daemon=True).start()

    def _generate_and_show_pie(self, month: str):
        monthly = [e for e in self.expenses if e.date.startswith(month)]
        if not monthly:
            self.root.after(0, lambda: [
                self.root.config(cursor=""),
                self.status_var.set("Ready"),
                messagebox.showinfo("No Data", f"No expenses in {month}.")
            ])
            return

        totals = defaultdict(float)
        for e in monthly:
            totals[e.category] += e.amount

        fig = Figure(figsize=(5, 4), dpi=100)
        ax = fig.add_subplot(111)
        labels = list(totals.keys())
        sizes = list(totals.values())
        ax.pie(sizes, labels=labels, autopct='%1.1f%%', startangle=140)
        ax.set_title(f"Spending - {month}")
        self.root.after(0, self._display_chart_window, fig, month)

    def _display_chart_window(self, fig: Figure, month: str):
        self.root.config(cursor="")
        self.status_var.set("Ready")
        win = Toplevel(self.root)
        win.title(f"Spending Pie Chart - {month}")
        canvas = FigureCanvasTkAgg(fig, master=win)
        canvas.draw()
        canvas.get_tk_widget().pack(side="top", fill="both", expand=True)
        ttk.Button(win, text="Close", command=win.destroy).pack(pady=5)

    def _save_data(self):
        try:
            save_expenses(self.expenses)
        except Exception as e:
            self.root.after(0, lambda: messagebox.showerror("Save Error", str(e)))

    def _on_close(self):
        save_expenses(self.expenses)
        self.root.destroy()

if __name__ == "__main__":
    root = Tk()
    app = ExpenseTrackerApp(root)
    root.mainloop()