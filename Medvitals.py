"""
MedVitals: Modern Pharmacy Inventory & Billing System
=====================================================
12th Grade CS Project — CustomTkinter + MySQL
Modern Pharmly-style Dashboard UI
=====================================================
"""

import customtkinter as ctk
import mysql.connector
from mysql.connector import Error
import tkinter as tk
from tkinter import ttk, messagebox
from datetime import date, datetime
import os
from dotenv import load_dotenv

# =========================================================
# LOAD ENV
# =========================================================
load_dotenv(os.path.join(os.path.dirname(__file__), ".env"))

# =========================================================
# THEME
# =========================================================
ctk.set_appearance_mode("light")
ctk.set_default_color_theme("green")

PRIMARY = "#C9E75B"
SIDEBAR = "#03363D"
BACKGROUND = "#F5F7F8"
CARD = "#FFFFFF"
TEXT = "#111827"
SUBTEXT = "#6B7280"
BORDER = "#E5E7EB"

SUCCESS = "#22C55E"
WARNING = "#F59E0B"
DANGER = "#EF4444"

# =========================================================
# DATABASE
# =========================================================
class Database:
    def __init__(self, host, user, password, database):

        self.config = {
            "host": host,
            "user": user,
            "password": password,
            "database": database
        }

        self.conn = None
        self.connect()

    def connect(self):
        try:
            self.conn = mysql.connector.connect(**self.config)
            print("[DB] Connected successfully")
        except Error as e:
            messagebox.showerror("Database Error", str(e))
            raise SystemExit

    def _ensure_connection(self):
        if not self.conn or not self.conn.is_connected():
            self.connect()

    def initialize_tables(self):

        self._ensure_connection()
        cursor = self.conn.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS Inventory(
                medicine_id INT AUTO_INCREMENT PRIMARY KEY,
                name VARCHAR(150),
                category VARCHAR(80),
                stock_quantity INT,
                price_per_unit DECIMAL(10,2),
                expiry_date DATE
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS Sales(
                invoice_id INT AUTO_INCREMENT PRIMARY KEY,
                sale_date DATETIME DEFAULT CURRENT_TIMESTAMP,
                total_amount DECIMAL(10,2)
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS SalesDetails(
                detail_id INT AUTO_INCREMENT PRIMARY KEY,
                invoice_id INT,
                medicine_id INT,
                quantity_sold INT,
                subtotal DECIMAL(10,2),
                FOREIGN KEY(invoice_id) REFERENCES Sales(invoice_id),
                FOREIGN KEY(medicine_id) REFERENCES Inventory(medicine_id)
            )
        """)

        self.conn.commit()
        cursor.close()

    # =====================================================
    # INVENTORY
    # =====================================================
    def get_all_medicines(self, search=""):

        self._ensure_connection()

        cursor = self.conn.cursor(dictionary=True)

        query = """
            SELECT *
            FROM Inventory
            WHERE name LIKE %s OR category LIKE %s
            ORDER BY name
        """

        like = f"%{search}%"

        cursor.execute(query, (like, like))

        rows = cursor.fetchall()

        cursor.close()

        return rows

    def add_medicine(self, name, category, stock, price, expiry):

        cursor = self.conn.cursor()

        cursor.execute("""
            INSERT INTO Inventory
            (name, category, stock_quantity, price_per_unit, expiry_date)
            VALUES(%s,%s,%s,%s,%s)
        """, (name, category, stock, price, expiry))

        self.conn.commit()
        cursor.close()

    def update_medicine(self, med_id, name, category, stock, price, expiry):

        cursor = self.conn.cursor()

        cursor.execute("""
            UPDATE Inventory
            SET name=%s,
                category=%s,
                stock_quantity=%s,
                price_per_unit=%s,
                expiry_date=%s
            WHERE medicine_id=%s
        """, (name, category, stock, price, expiry, med_id))

        self.conn.commit()
        cursor.close()

    def delete_medicine(self, med_id):

        cursor = self.conn.cursor()

        cursor.execute(
            "DELETE FROM Inventory WHERE medicine_id=%s",
            (med_id,)
        )

        self.conn.commit()
        cursor.close()

    def get_medicine_by_id(self, med_id):

        cursor = self.conn.cursor(dictionary=True)

        cursor.execute(
            "SELECT * FROM Inventory WHERE medicine_id=%s",
            (med_id,)
        )

        row = cursor.fetchone()

        cursor.close()

        return row

    # =====================================================
    # LOW STOCK
    # =====================================================
    def get_low_stock(self, threshold=10):

        cursor = self.conn.cursor(dictionary=True)

        cursor.execute("""
            SELECT *
            FROM Inventory
            WHERE stock_quantity < %s
            ORDER BY stock_quantity ASC
        """, (threshold,))

        rows = cursor.fetchall()

        cursor.close()

        return rows

    # =====================================================
    # SALES
    # =====================================================
    def process_sale(self, cart_items):

        cursor = self.conn.cursor()

        try:

            self.conn.start_transaction()

            total = sum(item["subtotal"] for item in cart_items)

            cursor.execute("""
                INSERT INTO Sales(sale_date, total_amount)
                VALUES(NOW(), %s)
            """, (total,))

            invoice_id = cursor.lastrowid

            for item in cart_items:

                cursor.execute("""
                    INSERT INTO SalesDetails
                    (invoice_id, medicine_id, quantity_sold, subtotal)
                    VALUES(%s,%s,%s,%s)
                """, (
                    invoice_id,
                    item["medicine_id"],
                    item["quantity_sold"],
                    item["subtotal"]
                ))

                cursor.execute("""
                    UPDATE Inventory
                    SET stock_quantity = stock_quantity - %s
                    WHERE medicine_id=%s
                    AND stock_quantity >= %s
                """, (
                    item["quantity_sold"],
                    item["medicine_id"],
                    item["quantity_sold"]
                ))

                if cursor.rowcount == 0:
                    raise ValueError("Insufficient stock")

            self.conn.commit()

            cursor.close()

            return invoice_id

        except Exception as e:

            self.conn.rollback()
            cursor.close()
            raise e

    def get_invoices(self):

        cursor = self.conn.cursor(dictionary=True)

        cursor.execute("""
            SELECT *
            FROM Sales
            ORDER BY sale_date DESC
        """)

        rows = cursor.fetchall()

        cursor.close()

        return rows

    def get_invoice_details(self, invoice_id):

        cursor = self.conn.cursor(dictionary=True)

        cursor.execute("""
            SELECT i.name,
                   sd.quantity_sold,
                   i.price_per_unit,
                   sd.subtotal
            FROM SalesDetails sd
            JOIN Inventory i
            ON sd.medicine_id = i.medicine_id
            WHERE sd.invoice_id = %s
        """, (invoice_id,))

        rows = cursor.fetchall()

        cursor.close()

        return rows

    def close(self):

        if self.conn and self.conn.is_connected():
            self.conn.close()


# =========================================================
# CONNECTION DIALOG
# =========================================================
def _load_env_config():
    return {
        "host": os.getenv("DB_HOST", ""),
        "user": os.getenv("DB_USER", ""),
        "password": os.getenv("DB_PASSWORD", ""),
        "database": os.getenv("DB_NAME", "")
    }


def _env_complete(cfg):
    return all(cfg[k] for k in ("host", "user", "database"))


class ConnectionDialog(ctk.CTkToplevel):

    def __init__(self, parent):

        super().__init__(parent)

        self.title("Database Connection")
        self.geometry("420x360")
        self.resizable(False, False)

        self.db = None

        env = _load_env_config()

        ctk.CTkLabel(
            self,
            text="🏥 MedVitals",
            font=ctk.CTkFont(size=28, weight="bold")
        ).pack(pady=(30, 10))

        form = ctk.CTkFrame(
            self,
            fg_color=CARD,
            corner_radius=20
        )

        form.pack(fill="x", padx=24, pady=12)

        fields = [
            ("Host", env["host"]),
            ("User", env["user"]),
            ("Password", env["password"]),
            ("Database", env["database"])
        ]

        self.entries = {}

        for label, value in fields:

            ctk.CTkLabel(form, text=label).pack(
                anchor="w",
                padx=16,
                pady=(12, 4)
            )

            entry = ctk.CTkEntry(
                form,
                height=42,
                corner_radius=12
            )

            entry.insert(0, value)

            entry.pack(fill="x", padx=16)

            self.entries[label] = entry

        ctk.CTkButton(
            self,
            text="Connect",
            fg_color=PRIMARY,
            text_color="black",
            hover_color="#B4D943",
            height=45,
            command=self._connect
        ).pack(fill="x", padx=24, pady=24)

    def _connect(self):

        try:

            db = Database(
                host=self.entries["Host"].get(),
                user=self.entries["User"].get(),
                password=self.entries["Password"].get(),
                database=self.entries["Database"].get()
            )

            db.initialize_tables()

            self.db = db

            self.destroy()

        except Exception as e:
            messagebox.showerror("Connection Error", str(e))


# =========================================================
# TREEVIEW STYLE
# =========================================================
def setup_treeview_style():

    style = ttk.Style()

    style.theme_use("clam")

    style.configure(
        "Treeview",
        background="white",
        foreground=TEXT,
        rowheight=38,
        fieldbackground="white",
        borderwidth=0,
        font=("Segoe UI", 10)
    )

    style.configure(
        "Treeview.Heading",
        background="#F3F4F6",
        foreground="#374151",
        relief="flat",
        font=("Segoe UI", 10, "bold")
    )

    style.map(
        "Treeview",
        background=[("selected", "#D9F99D")],
        foreground=[("selected", "black")]
    )


# =========================================================
# INVENTORY TAB
# =========================================================
class InventoryTab(ctk.CTkFrame):

    def __init__(self, parent, db, on_stock_change):

        super().__init__(parent, fg_color=BACKGROUND)

        self.db = db
        self.on_stock_change = on_stock_change

        self.selected_id = None

        self.build_ui()

        self.refresh_table()

    def build_ui(self):

        setup_treeview_style()

        top = ctk.CTkFrame(self, fg_color=BACKGROUND)
        top.pack(fill="x", padx=24, pady=(12, 6))

        self.search_var = tk.StringVar()

        self.search_var.trace_add(
            "write",
            lambda *_: self.refresh_table()
        )

        ctk.CTkEntry(
            top,
            textvariable=self.search_var,
            width=320,
            height=42,
            corner_radius=20,
            placeholder_text="Search medicine..."
        ).pack(side="right")

        # =====================================================
        # TABLE
        # =====================================================
        table_frame = ctk.CTkFrame(
            self,
            fg_color=CARD,
            corner_radius=20
        )

        table_frame.pack(
            fill="both",
            expand=True,
            padx=24,
            pady=12
        )

        cols = (
            "ID",
            "Name",
            "Category",
            "Stock",
            "Price",
            "Expiry"
        )

        self.tree = ttk.Treeview(
            table_frame,
            columns=cols,
            show="headings"
        )

        for col in cols:
            self.tree.heading(col, text=col)
            self.tree.column(col, anchor="center")

        self.tree.pack(fill="both", expand=True, padx=12, pady=12)

        self.tree.bind("<<TreeviewSelect>>", self.on_select)

        # =====================================================
        # FORM
        # =====================================================
        form = ctk.CTkFrame(
            self,
            fg_color=CARD,
            corner_radius=20
        )

        form.pack(fill="x", padx=24, pady=12)

        labels = [
            "Name",
            "Category",
            "Stock",
            "Price",
            "Expiry"
        ]

        self.vars = {
            l: tk.StringVar()
            for l in labels
        }

        for i, label in enumerate(labels):

            ctk.CTkLabel(form, text=label).grid(
                row=0,
                column=i,
                padx=8,
                pady=(16, 4)
            )

            ctk.CTkEntry(
                form,
                textvariable=self.vars[label],
                width=140,
                height=40,
                corner_radius=12
            ).grid(row=1, column=i, padx=8, pady=(0, 16))

        btn_frame = ctk.CTkFrame(form, fg_color="transparent")
        btn_frame.grid(row=1, column=5)

        ctk.CTkButton(
            btn_frame,
            text="Add",
            fg_color=PRIMARY,
            text_color="black",
            hover_color="#B4D943",
            command=self.add
        ).pack(side="left", padx=4)

        ctk.CTkButton(
            btn_frame,
            text="Update",
            fg_color="#0F766E",
            hover_color="#115E59",
            command=self.update
        ).pack(side="left", padx=4)

        ctk.CTkButton(
            btn_frame,
            text="Delete",
            fg_color=DANGER,
            hover_color="#DC2626",
            command=self.delete
        ).pack(side="left", padx=4)

    def refresh_table(self):

        for row in self.tree.get_children():
            self.tree.delete(row)

        rows = self.db.get_all_medicines(
            self.search_var.get()
        )

        for r in rows:

            self.tree.insert(
                "",
                "end",
                iid=str(r["medicine_id"]),
                values=(
                    r["medicine_id"],
                    r["name"],
                    r["category"],
                    r["stock_quantity"],
                    f"₹{r['price_per_unit']}",
                    str(r["expiry_date"])
                )
            )

    def on_select(self, _):

        sel = self.tree.selection()

        if not sel:
            return

        self.selected_id = int(sel[0])

        med = self.db.get_medicine_by_id(self.selected_id)

        self.vars["Name"].set(med["name"])
        self.vars["Category"].set(med["category"])
        self.vars["Stock"].set(med["stock_quantity"])
        self.vars["Price"].set(med["price_per_unit"])
        self.vars["Expiry"].set(str(med["expiry_date"]))

    def get_values(self):

        try:

            return (
                self.vars["Name"].get(),
                self.vars["Category"].get(),
                int(self.vars["Stock"].get()),
                float(self.vars["Price"].get()),
                self.vars["Expiry"].get()
            )

        except:
            messagebox.showerror(
                "Error",
                "Invalid form values"
            )

            return None

    def add(self):

        vals = self.get_values()

        if vals:
            self.db.add_medicine(*vals)
            self.refresh_table()

    def update(self):

        if not self.selected_id:
            return

        vals = self.get_values()

        if vals:
            self.db.update_medicine(
                self.selected_id,
                *vals
            )

            self.refresh_table()

    def delete(self):

        if not self.selected_id:
            return

        self.db.delete_medicine(self.selected_id)

        self.refresh_table()


# =========================================================
# BILLING TAB
# =========================================================
class BillingTab(ctk.CTkFrame):

    def __init__(self, parent, db, on_sale_done):

        super().__init__(parent, fg_color=BACKGROUND)

        self.db = db
        self.on_sale_done = on_sale_done

        self.cart = []

        self.build_ui()

    def build_ui(self):

        setup_treeview_style()

        left = ctk.CTkFrame(
            self,
            fg_color=CARD,
            corner_radius=20
        )

        left.pack(
            side="left",
            fill="y",
            padx=24,
            pady=24
        )

        self.med_list = tk.Listbox(
            left,
            font=("Segoe UI", 11),
            bg="white",
            relief="flat"
        )

        self.med_list.pack(
            fill="both",
            expand=True,
            padx=12,
            pady=12
        )

        self.med_data = self.db.get_all_medicines()

        for m in self.med_data:
            self.med_list.insert(
                "end",
                f"{m['name']} | Stock {m['stock_quantity']}"
            )

        self.qty_var = tk.StringVar(value="1")

        ctk.CTkEntry(
            left,
            textvariable=self.qty_var
        ).pack(fill="x", padx=12, pady=6)

        ctk.CTkButton(
            left,
            text="Add To Cart",
            fg_color="#0F766E",
            hover_color="#115E59",
            command=self.add_cart
        ).pack(fill="x", padx=12, pady=12)

        # =====================================================
        # CART
        # =====================================================
        right = ctk.CTkFrame(
            self,
            fg_color=CARD,
            corner_radius=20
        )

        right.pack(
            side="left",
            fill="both",
            expand=True,
            padx=(0, 24),
            pady=24
        )

        cols = (
            "Medicine",
            "Qty",
            "Price",
            "Subtotal"
        )

        self.cart_tree = ttk.Treeview(
            right,
            columns=cols,
            show="headings"
        )

        for c in cols:
            self.cart_tree.heading(c, text=c)

        self.cart_tree.pack(
            fill="both",
            expand=True,
            padx=12,
            pady=12
        )

        self.total_label = ctk.CTkLabel(
            right,
            text="₹0.00",
            font=ctk.CTkFont(size=32, weight="bold")
        )

        self.total_label.pack(pady=10)

        ctk.CTkButton(
            right,
            text="Generate Invoice",
            fg_color="#0F766E",
            hover_color="#115E59",
            height=48,
            command=self.process_sale
        ).pack(fill="x", padx=12, pady=12)

    def add_cart(self):

        sel = self.med_list.curselection()

        if not sel:
            return

        med = self.med_data[sel[0]]

        qty = int(self.qty_var.get())

        subtotal = qty * float(med["price_per_unit"])

        self.cart.append({
            "medicine_id": med["medicine_id"],
            "name": med["name"],
            "quantity_sold": qty,
            "subtotal": subtotal
        })

        self.refresh_cart()

    def refresh_cart(self):

        for row in self.cart_tree.get_children():
            self.cart_tree.delete(row)

        total = 0

        for item in self.cart:

            self.cart_tree.insert(
                "",
                "end",
                values=(
                    item["name"],
                    item["quantity_sold"],
                    item["subtotal"] / item["quantity_sold"],
                    item["subtotal"]
                )
            )

            total += item["subtotal"]

        self.total_label.configure(
            text=f"₹{total:.2f}"
        )

    def process_sale(self):

        if not self.cart:
            return

        try:

            invoice_id = self.db.process_sale(self.cart)

            messagebox.showinfo(
                "Success",
                f"Invoice #{invoice_id} generated"
            )

            self.cart.clear()

            self.refresh_cart()

            self.on_sale_done()

        except Exception as e:

            messagebox.showerror(
                "Transaction Failed",
                str(e)
            )


# =========================================================
# ALERT TAB
# =========================================================
class LowStockTab(ctk.CTkFrame):

    def __init__(self, parent, db):

        super().__init__(parent, fg_color=BACKGROUND)

        self.db = db

        self.build_ui()

        self.refresh()

    def build_ui(self):

        self.scroll = ctk.CTkScrollableFrame(
            self,
            fg_color=BACKGROUND
        )

        self.scroll.pack(
            fill="both",
            expand=True,
            padx=24,
            pady=24
        )

    def refresh(self):

        for widget in self.scroll.winfo_children():
            widget.destroy()

        meds = self.db.get_low_stock(10)

        if not meds:

            ctk.CTkLabel(
                self.scroll,
                text="All stocks are healthy",
                text_color=SUCCESS
            ).pack(pady=20)

        for m in meds:

            card = ctk.CTkFrame(
                self.scroll,
                fg_color=CARD,
                corner_radius=18
            )

            card.pack(fill="x", pady=8)

            ctk.CTkLabel(
                card,
                text=m["name"],
                font=ctk.CTkFont(size=18, weight="bold")
            ).pack(anchor="w", padx=18, pady=(16, 4))

            ctk.CTkLabel(
                card,
                text=f"Only {m['stock_quantity']} units remaining",
                text_color=DANGER
            ).pack(anchor="w", padx=18, pady=(0, 16))


# =========================================================
# INVOICE TAB
# =========================================================
class InvoiceTab(ctk.CTkFrame):

    def __init__(self, parent, db):

        super().__init__(parent, fg_color=BACKGROUND)

        self.db = db

        self.build_ui()

        self.refresh()

    def build_ui(self):

        setup_treeview_style()

        frame = ctk.CTkFrame(
            self,
            fg_color=CARD,
            corner_radius=20
        )

        frame.pack(
            fill="both",
            expand=True,
            padx=24,
            pady=24
        )

        cols = (
            "Invoice",
            "Date",
            "Amount"
        )

        self.tree = ttk.Treeview(
            frame,
            columns=cols,
            show="headings"
        )

        for c in cols:
            self.tree.heading(c, text=c)

        self.tree.pack(
            fill="both",
            expand=True,
            padx=12,
            pady=12
        )

    def refresh(self):

        for row in self.tree.get_children():
            self.tree.delete(row)

        for inv in self.db.get_invoices():

            self.tree.insert(
                "",
                "end",
                values=(
                    inv["invoice_id"],
                    str(inv["sale_date"]),
                    f"₹{inv['total_amount']}"
                )
            )


# =========================================================
# MAIN APP
# =========================================================
class MedVitalsApp(ctk.CTk):

    def __init__(self, db):

        super().__init__()

        self.db = db

        self.title("MedVitals")
        self.geometry("1440x900")
        self.configure(fg_color=BACKGROUND)

        self.build_ui()

        self.protocol(
            "WM_DELETE_WINDOW",
            self.on_close
        )

    def build_ui(self):

        container = ctk.CTkFrame(
            self,
            fg_color=BACKGROUND
        )

        container.pack(fill="both", expand=True)

        # =====================================================
        # SIDEBAR
        # =====================================================
        sidebar = ctk.CTkFrame(
            container,
            width=240,
            fg_color=SIDEBAR,
            corner_radius=0
        )

        sidebar.pack(side="left", fill="y")

        ctk.CTkLabel(
            sidebar,
            text="🏥 MedVitals",
            text_color="white",
            font=ctk.CTkFont(size=28, weight="bold")
        ).pack(anchor="w", padx=24, pady=36)

        self.pages = {}

        navs = [
            ("Inventory", "inventory"),
            ("Billing", "billing"),
            ("Alerts", "alerts"),
            ("Invoices", "invoices")
        ]

        self.buttons = {}

        for text, key in navs:

            btn = ctk.CTkButton(
                sidebar,
                text=text,
                fg_color="transparent",
                hover_color="#0B4A54",
                anchor="w",
                height=46,
                command=lambda k=key: self.show(k)
            )

            btn.pack(fill="x", padx=18, pady=6)

            self.buttons[key] = btn

        # =====================================================
        # MAIN AREA
        # =====================================================
        main = ctk.CTkFrame(
            container,
            fg_color=BACKGROUND
        )

        main.pack(side="left", fill="both", expand=True)

        # Header
        header = ctk.CTkFrame(
            main,
            fg_color=BACKGROUND
        )

        header.pack(fill="x", padx=30, pady=24)

        ctk.CTkLabel(
            header,
            text="Product Dashboard",
            font=ctk.CTkFont(size=34, weight="bold"),
            text_color=TEXT
        ).pack(anchor="w")

        ctk.CTkLabel(
            header,
            text="Manage pharmacy inventory and billing",
            text_color=SUBTEXT
        ).pack(anchor="w")

        # Stats
        stats = ctk.CTkFrame(
            main,
            fg_color=BACKGROUND
        )

        stats.pack(fill="x", padx=30)

        self.stat_card(
            stats,
            "Total Products",
            str(len(self.db.get_all_medicines())),
            0
        )

        self.stat_card(
            stats,
            "Low Stock",
            str(len(self.db.get_low_stock())),
            1
        )

        self.stat_card(
            stats,
            "Invoices",
            str(len(self.db.get_invoices())),
            2
        )

        # Pages
        self.page_container = ctk.CTkFrame(
            main,
            fg_color=BACKGROUND
        )

        self.page_container.pack(
            fill="both",
            expand=True
        )

        self.inventory = InventoryTab(
            self.page_container,
            self.db,
            lambda: None
        )

        self.billing = BillingTab(
            self.page_container,
            self.db,
            self.refresh_all
        )

        self.alerts = LowStockTab(
            self.page_container,
            self.db
        )

        self.invoices = InvoiceTab(
            self.page_container,
            self.db
        )

        self.pages["inventory"] = self.inventory
        self.pages["billing"] = self.billing
        self.pages["alerts"] = self.alerts
        self.pages["invoices"] = self.invoices

        for page in self.pages.values():
            page.place(
                relx=0,
                rely=0,
                relwidth=1,
                relheight=1
            )

        self.show("inventory")

    def stat_card(self, parent, title, value, col):

        card = ctk.CTkFrame(
            parent,
            fg_color=CARD,
            corner_radius=20,
            height=120
        )

        card.grid(row=0, column=col, padx=10, pady=10, sticky="ew")

        parent.grid_columnconfigure(col, weight=1)

        ctk.CTkLabel(
            card,
            text=title,
            text_color=SUBTEXT
        ).pack(anchor="w", padx=20, pady=(20, 4))

        ctk.CTkLabel(
            card,
            text=value,
            font=ctk.CTkFont(size=32, weight="bold")
        ).pack(anchor="w", padx=20)

    def show(self, name):

        for p in self.pages.values():
            p.lower()

        self.pages[name].lift()

        for key, btn in self.buttons.items():

            if key == name:
                btn.configure(
                    fg_color=PRIMARY,
                    text_color="black"
                )

            else:
                btn.configure(
                    fg_color="transparent",
                    text_color="white"
                )

    def refresh_all(self):

        self.inventory.refresh_table()
        self.alerts.refresh()
        self.invoices.refresh()

    def on_close(self):

        self.db.close()
        self.destroy()


# =========================================================
# MAIN
# =========================================================
def main():

    root = ctk.CTk()

    root.withdraw()

    cfg = _load_env_config()

    if _env_complete(cfg):

        try:

            db = Database(**cfg)

            db.initialize_tables()

        except Exception:

            dialog = ConnectionDialog(root)

            root.wait_window(dialog)

            if dialog.db is None:
                return

            db = dialog.db

    else:

        dialog = ConnectionDialog(root)

        root.wait_window(dialog)

        if dialog.db is None:
            return

        db = dialog.db

    root.destroy()

    app = MedVitalsApp(db)

    app.mainloop()


if __name__ == "__main__":
    main()