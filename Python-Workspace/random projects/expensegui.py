import tkinter as tk
from tkinter import messagebox, simpledialog
from datetime import datetime

file = "random projects\\expense_tracker.txt"

def viewexpenses():
    try:
        with open(file, "r") as f:
            lines = f.readlines()
            if not lines:
                messagebox.showinfo("Expenses", "No expenses found.")
                return []
            expenses = "\n".join(f"{i+1}: {line.strip()}" for i, line in enumerate(lines))
            messagebox.showinfo("Expenses", expenses)
        return lines
    except FileNotFoundError:
        messagebox.showerror("Error", "File not found.")
        return []

def writexpenses():
    name = simpledialog.askstring("Input", "Name of expense:")
    if not name:
        return
    amount = simpledialog.askstring("Input", "Amount:")
    if not amount:
        return
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    line = f"{now} | {name} | {amount}\n"
    with open(file, "a") as f:
        f.write(line)
    messagebox.showinfo("Success", "Expense recorded.")

def editexpenses():
    lines = viewexpenses()
    if not lines:
        return
    linenumber = simpledialog.askinteger("Input", "Which line do you want to edit?")
    if not linenumber or not (1 <= linenumber <= len(lines)):
        messagebox.showerror("Error", "Invalid line number.")
        return
    name = simpledialog.askstring("Input", "New name of expense:")
    amount = simpledialog.askstring("Input", "New amount:")
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    lines[linenumber - 1] = f"{now} | {name} | {amount}\n"
    with open(file, "w") as f:
        f.writelines(lines)
    messagebox.showinfo("Success", "Expense updated.")

def deleteexpenses():
    lines = viewexpenses()
    if not lines:
        return
    linenumber = simpledialog.askinteger("Input", "Which line do you want to delete?")
    if not linenumber or not (1 <= linenumber <= len(lines)):
        messagebox.showerror("Error", "Invalid line number.")
        return
    del lines[linenumber - 1]
    with open(file, "w") as f:
        f.writelines(lines)
    messagebox.showinfo("Success", "Expense deleted.")

root = tk.Tk()
root.title("Expense Tracker")

tk.Button(root, text="View Expenses", command=viewexpenses).pack(fill="x")
tk.Button(root, text="Add Expense", command=writexpenses).pack(fill="x")
tk.Button(root, text="Edit Expense", command=editexpenses).pack(fill="x")
tk.Button(root, text="Delete Expense", command=deleteexpenses).pack(fill="x")
tk.Button(root, text="Quit", command=root.quit).pack(fill="x")

root.mainloop()