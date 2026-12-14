import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
import hashlib
import json
import os
import sys

# ---------------- SETTINGS ----------------
DEFAULT_PASSWORD = "admin123"   # first-time password; admin can change it inside the app


def hash_pw(text):
    """Turn a password into a scrambled string so it is not stored as plain text."""
    return hashlib.sha256(text.encode()).hexdigest()


password_hash = hash_pw(DEFAULT_PASSWORD)

# Save files next to the script (or next to the .exe after PyInstaller)
if getattr(sys, "frozen", False):
    BASE = os.path.dirname(sys.executable)
else:
    BASE = os.path.dirname(os.path.abspath(__file__))

DATA_FILE = os.path.join(BASE, "menu.json")
BILL_FILE = os.path.join(BASE, "bill.txt")

# Optional sample dishes. The menu starts EMPTY; the admin builds his own list
# (or can load these samples from the Admin panel).
sample_menu = {
    "Soup": 100, "Tea": 50, "Coffee": 100, "Cold Coffee": 150,
    "Pasta": 400, "Sandwich": 300, "Burger": 250, "Pizza": 800,
    "Fries": 150, "Slush": 120, "Cold Drink": 80, "Water": 20,
}

menu = {}            # item -> price (set by admin)
tax_rate = 5.0       # percent (set by admin)
order = []           # list of (item, qty, price)


# ---------------- SAVE / LOAD ----------------
def load_data():
    global tax_rate, password_hash
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE) as f:
                data = json.load(f)
            menu.clear()
            menu.update({k: float(v) for k, v in data["menu"].items()})
            tax_rate = float(data["tax"])
            password_hash = data.get("password_hash", hash_pw(DEFAULT_PASSWORD))
            return
        except Exception:
            pass
    menu.clear()          # no saved file yet: start with an empty menu
    tax_rate = 5.0
    password_hash = hash_pw(DEFAULT_PASSWORD)


def save_data():
    with open(DATA_FILE, "w") as f:
        json.dump({"menu": menu, "tax": tax_rate, "password_hash": password_hash},
                  f, indent=4)


# ---------------- ORDER FUNCTIONS ----------------
def calculate_totals():
    subtotal = sum(qty * price for item, qty, price in order)
    tax = subtotal * tax_rate / 100
    return subtotal, tax, subtotal + tax


def refresh_menu():
    for row in menu_tree.get_children():
        menu_tree.delete(row)
    for name, price in menu.items():
        menu_tree.insert("", "end", iid=name, values=(name, f"{price:.2f}"))
    if menu:
        hint_var.set("")
    else:
        hint_var.set("No dishes yet.\nAdmin: click 'Admin (Set Prices)' to add dishes.")


def refresh_order():
    for row in order_tree.get_children():
        order_tree.delete(row)
    for item, qty, price in order:
        order_tree.insert("", "end", values=(item, qty, f"{qty * price:.2f}"))

    subtotal, tax, total = calculate_totals()
    subtotal_var.set(f"Subtotal:  Rs. {subtotal:.2f}")
    tax_var.set(f"Tax ({tax_rate:g}%):  Rs. {tax:.2f}")
    total_var.set(f"Total:  Rs. {total:.2f}")


def add_to_order():
    selected = menu_tree.selection()
    if not selected:
        messagebox.showwarning("No item", "Please select an item from the menu.")
        return

    item = selected[0]
    try:
        qty = int(qty_var.get())
    except ValueError:
        messagebox.showerror("Invalid quantity", "Quantity must be a whole number.")
        return
    if qty <= 0:
        messagebox.showerror("Invalid quantity", "Quantity must be at least 1.")
        return

    order.append((item, qty, menu[item]))
    qty_var.set("1")
    refresh_order()


def remove_selected():
    selected = order_tree.selection()
    if not selected:
        messagebox.showwarning("No item", "Select an order line to remove.")
        return
    del order[order_tree.index(selected[0])]
    refresh_order()


def clear_order():
    if order and messagebox.askyesno("Clear order", "Remove all items from the order?"):
        order.clear()
        refresh_order()


def generate_bill():
    if not order:
        messagebox.showwarning("Empty order", "No items in the order yet.")
        return

    subtotal, tax, total = calculate_totals()
    lines = ["------ CAFE BILL ------"]
    for item, qty, price in order:
        lines.append(f"{item} x {qty} @ Rs. {price:.2f} = Rs. {qty * price:.2f}")
    lines.append("-----------------------")
    lines.append(f"Subtotal: Rs. {subtotal:.2f}")
    lines.append(f"Tax ({tax_rate:g}%): Rs. {tax:.2f}")
    lines.append(f"Total:    Rs. {total:.2f}")
    bill_text = "\n".join(lines)

    messagebox.showinfo("Bill", bill_text)

    if messagebox.askyesno("Save bill", "Save this bill to bill.txt?"):
        with open(BILL_FILE, "w") as f:
            f.write(bill_text)
        messagebox.showinfo("Saved", f"Bill saved to:\n{BILL_FILE}")

    order.clear()
    refresh_order()


def exit_app():
    if messagebox.askyesno("Exit", "Are you sure you want to exit?"):
        root.destroy()


# ---------------- ADMIN PANEL ----------------
def open_admin():
    password = simpledialog.askstring(
        "Admin Login", "Enter admin password:", show="*", parent=root)
    if password is None:
        return
    if hash_pw(password) != password_hash:
        messagebox.showerror("Access denied", "Wrong password.")
        return

    win = tk.Toplevel(root)
    win.title("Admin Panel - Manage Menu and Prices")
    win.geometry("470x690")
    win.configure(bg="#f5efe6")
    win.grab_set()

    tk.Label(win, text="Admin Panel", font=("Arial", 16, "bold"),
             bg="#6f4e37", fg="white", pady=8).pack(fill="x")

    admin_tree = ttk.Treeview(win, columns=("item", "price"), show="headings", height=10)
    admin_tree.heading("item", text="Item")
    admin_tree.heading("price", text="Price (Rs.)")
    admin_tree.column("item", width=250)
    admin_tree.column("price", width=120, anchor="center")
    admin_tree.pack(padx=15, pady=10, fill="x")

    def refresh_admin():
        for row in admin_tree.get_children():
            admin_tree.delete(row)
        for name, price in menu.items():
            admin_tree.insert("", "end", iid=name, values=(name, f"{price:.2f}"))

    def changed():
        """Save, then refresh both the admin list and the main menu."""
        save_data()
        refresh_admin()
        refresh_menu()
        refresh_order()
        name_var.set("")
        price_var.set("")

    # ---- input fields ----
    form = tk.Frame(win, bg="#f5efe6")
    form.pack(pady=5)
    name_var = tk.StringVar()
    price_var = tk.StringVar()

    tk.Label(form, text="Item name:", bg="#f5efe6", font=("Arial", 11)).grid(row=0, column=0, sticky="e", pady=4)
    tk.Entry(form, textvariable=name_var, width=25).grid(row=0, column=1, padx=8)
    tk.Label(form, text="Price (Rs.):", bg="#f5efe6", font=("Arial", 11)).grid(row=1, column=0, sticky="e", pady=4)
    tk.Entry(form, textvariable=price_var, width=25).grid(row=1, column=1, padx=8)

    def on_select(event):
        sel = admin_tree.selection()
        if sel:
            name_var.set(sel[0])
            price_var.set(f"{menu[sel[0]]:.2f}")

    admin_tree.bind("<<TreeviewSelect>>", on_select)

    def read_inputs():
        name = name_var.get().strip()
        if not name:
            messagebox.showerror("Missing name", "Enter an item name.", parent=win)
            return None
        try:
            price = float(price_var.get())
        except ValueError:
            messagebox.showerror("Invalid price", "Price must be a number.", parent=win)
            return None
        if price <= 0:
            messagebox.showerror("Invalid price", "Price must be greater than 0.", parent=win)
            return None
        return name, price

    def add_item():
        data = read_inputs()
        if not data:
            return
        name, price = data
        if name in menu:
            messagebox.showerror("Already exists",
                                 "This item exists. Select it and use Update.", parent=win)
            return
        menu[name] = price
        changed()

    def update_item():
        sel = admin_tree.selection()
        if not sel:
            messagebox.showwarning("No item", "Select an item to update.", parent=win)
            return
        data = read_inputs()
        if not data:
            return
        name, price = data
        old = sel[0]
        if name != old and name in menu:
            messagebox.showerror("Already exists", "Another item has that name.", parent=win)
            return
        new_menu = {}
        for key, value in menu.items():       # keep the original order
            if key == old:
                new_menu[name] = price
            else:
                new_menu[key] = value
        menu.clear()
        menu.update(new_menu)
        changed()

    def delete_item():
        sel = admin_tree.selection()
        if not sel:
            messagebox.showwarning("No item", "Select an item to delete.", parent=win)
            return
        if messagebox.askyesno("Delete", f"Delete '{sel[0]}' from the menu?", parent=win):
            del menu[sel[0]]
            changed()

    btns = tk.Frame(win, bg="#f5efe6")
    btns.pack(pady=8)
    tk.Button(btns, text="Add Item", command=add_item, bg="#4caf50", fg="white",
              width=12).pack(side="left", padx=4)
    tk.Button(btns, text="Update Selected", command=update_item, bg="#2196f3", fg="white",
              width=14).pack(side="left", padx=4)
    tk.Button(btns, text="Delete Selected", command=delete_item, bg="#e53935", fg="white",
              width=14).pack(side="left", padx=4)

    def load_sample():
        # adds the sample dishes; dishes you already have are kept as they are
        for name, price in sample_menu.items():
            menu.setdefault(name, float(price))
        changed()

    def clear_all():
        if not menu:
            messagebox.showinfo("Empty", "The menu is already empty.", parent=win)
            return
        if messagebox.askyesno("Clear all",
                               "Delete ALL dishes and start a new list?", parent=win):
            menu.clear()
            changed()

    btns2 = tk.Frame(win, bg="#f5efe6")
    btns2.pack(pady=4)
    tk.Button(btns2, text="Load Sample Dishes", command=load_sample,
              width=20).pack(side="left", padx=4)
    tk.Button(btns2, text="Clear All Dishes", command=clear_all,
              width=20).pack(side="left", padx=4)

    # ---- tax setting ----
    tax_frame = tk.Frame(win, bg="#f5efe6")
    tax_frame.pack(pady=8)
    tax_entry_var = tk.StringVar(value=f"{tax_rate:g}")
    tk.Label(tax_frame, text="Tax rate (%):", bg="#f5efe6", font=("Arial", 11)).pack(side="left")
    tk.Entry(tax_frame, textvariable=tax_entry_var, width=8).pack(side="left", padx=6)

    def set_tax():
        global tax_rate
        try:
            value = float(tax_entry_var.get())
        except ValueError:
            messagebox.showerror("Invalid tax", "Tax must be a number.", parent=win)
            return
        if not 0 <= value <= 100:
            messagebox.showerror("Invalid tax", "Tax must be between 0 and 100.", parent=win)
            return
        tax_rate = value
        save_data()
        refresh_order()
        messagebox.showinfo("Saved", f"Tax rate set to {tax_rate:g}%", parent=win)

    tk.Button(tax_frame, text="Set Tax", command=set_tax).pack(side="left")

    def change_password():
        global password_hash
        new1 = simpledialog.askstring("Change Password", "Enter new password:",
                                      show="*", parent=win)
        if not new1:
            return
        if len(new1) < 4:
            messagebox.showerror("Too short", "Use at least 4 characters.", parent=win)
            return
        new2 = simpledialog.askstring("Change Password", "Enter the new password again:",
                                      show="*", parent=win)
        if new1 != new2:
            messagebox.showerror("Mismatch", "The two passwords do not match.", parent=win)
            return
        password_hash = hash_pw(new1)
        save_data()
        messagebox.showinfo("Done", "Password changed. Use it the next time you log in.",
                            parent=win)

    tk.Button(win, text="Change Admin Password", command=change_password,
              width=24).pack(pady=(6, 0))
    tk.Button(win, text="Close Admin Panel", command=win.destroy).pack(pady=10)
    refresh_admin()


# ---------------- MAIN WINDOW ----------------
root = tk.Tk()
root.title("Cafe Management System")
root.geometry("840x560")
root.configure(bg="#f5efe6")

load_data()

tk.Label(root, text="Cafe Management System",
         font=("Arial", 20, "bold"), bg="#6f4e37", fg="white", pady=10).pack(fill="x")

main = tk.Frame(root, bg="#f5efe6")
main.pack(fill="both", expand=True, padx=15, pady=10)

# ---- Left: menu ----
left = tk.LabelFrame(main, text=" Menu ", font=("Arial", 12, "bold"),
                     bg="#f5efe6", padx=10, pady=10)
left.pack(side="left", fill="both", expand=True, padx=(0, 8))

menu_tree = ttk.Treeview(left, columns=("item", "price"), show="headings", height=12)
menu_tree.heading("item", text="Item")
menu_tree.heading("price", text="Price (Rs.)")
menu_tree.column("item", width=150)
menu_tree.column("price", width=90, anchor="center")
menu_tree.pack(fill="both", expand=True)

hint_var = tk.StringVar()
tk.Label(left, textvariable=hint_var, bg="#f5efe6", fg="#c62828",
         font=("Arial", 10, "italic")).pack()

qty_frame = tk.Frame(left, bg="#f5efe6")
qty_frame.pack(pady=8)
tk.Label(qty_frame, text="Quantity:", bg="#f5efe6", font=("Arial", 11)).pack(side="left")
qty_var = tk.StringVar(value="1")
tk.Spinbox(qty_frame, from_=1, to=50, textvariable=qty_var, width=5).pack(side="left", padx=5)

tk.Button(left, text="Add to Order", command=add_to_order,
          bg="#4caf50", fg="white", font=("Arial", 11, "bold")).pack(fill="x")
tk.Button(left, text="Admin (Set Prices)", command=open_admin,
          bg="#6f4e37", fg="white", font=("Arial", 11, "bold")).pack(fill="x", pady=(6, 0))

# ---- Right: order and bill ----
right = tk.LabelFrame(main, text=" Current Order ", font=("Arial", 12, "bold"),
                      bg="#f5efe6", padx=10, pady=10)
right.pack(side="right", fill="both", expand=True, padx=(8, 0))

order_tree = ttk.Treeview(right, columns=("item", "qty", "cost"), show="headings", height=9)
order_tree.heading("item", text="Item")
order_tree.heading("qty", text="Qty")
order_tree.heading("cost", text="Cost (Rs.)")
order_tree.column("item", width=130)
order_tree.column("qty", width=50, anchor="center")
order_tree.column("cost", width=90, anchor="center")
order_tree.pack(fill="both", expand=True)

btn_row = tk.Frame(right, bg="#f5efe6")
btn_row.pack(fill="x", pady=6)
tk.Button(btn_row, text="Remove Selected", command=remove_selected).pack(side="left", expand=True, fill="x", padx=(0, 3))
tk.Button(btn_row, text="Clear Order", command=clear_order).pack(side="left", expand=True, fill="x", padx=(3, 0))

subtotal_var = tk.StringVar()
tax_var = tk.StringVar()
total_var = tk.StringVar()

tk.Label(right, textvariable=subtotal_var, bg="#f5efe6", font=("Arial", 11), anchor="w").pack(fill="x")
tk.Label(right, textvariable=tax_var, bg="#f5efe6", font=("Arial", 11), anchor="w").pack(fill="x")
tk.Label(right, textvariable=total_var, bg="#f5efe6", font=("Arial", 13, "bold"), anchor="w").pack(fill="x", pady=(2, 8))

tk.Button(right, text="Generate Bill", command=generate_bill,
          bg="#2196f3", fg="white", font=("Arial", 11, "bold")).pack(fill="x")
tk.Button(right, text="Exit", command=exit_app,
          bg="#e53935", fg="white", font=("Arial", 11, "bold")).pack(fill="x", pady=(6, 0))

refresh_menu()
refresh_order()

root.mainloop()