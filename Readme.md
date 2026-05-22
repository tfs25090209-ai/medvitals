# MedVitals — Pharmacy Inventory & Billing System
### 12th Grade Computer Science Project

---

## Project Structure

```
MedVitals/
├── medvitals.py          ← Main application (run this)
├── setup_database.sql    ← Run in MySQL first to create DB + sample data
├── requirements.txt      ← Python packages to install
└── README.md             ← This file
```

---

## Setup Instructions

### Step 1 — Install Python packages
```bash
pip install customtkinter mysql-connector-python
```

### Step 2 — Set up the MySQL database
Open MySQL Workbench (or any MySQL client) and run:
```sql
source /path/to/MedVitals/setup_database.sql
```
This creates the `medvitals` database with all three tables and 20 sample medicines.

### Step 3 — Run the app
```bash
python medvitals.py
```
A connection dialog will appear. Fill in your MySQL host, username, password, and database name (`medvitals`).

---

## Database Schema

### Inventory
| Column         | Type          | Description                    |
|----------------|---------------|--------------------------------|
| medicine_id    | INT (PK, AI)  | Primary key, auto-incremented  |
| name           | VARCHAR(150)  | Medicine name + dosage         |
| category       | VARCHAR(80)   | e.g. Antibiotic, Antacid       |
| stock_quantity | INT           | Units in stock                 |
| price_per_unit | DECIMAL(10,2) | Price in Indian Rupees         |
| expiry_date    | DATE          | Manufacturing expiry date      |

### Sales
| Column       | Type          | Description                 |
|--------------|---------------|-----------------------------|
| invoice_id   | INT (PK, AI)  | Invoice number              |
| sale_date    | DATETIME      | Timestamp of sale           |
| total_amount | DECIMAL(10,2) | Total bill amount           |

### SalesDetails
| Column        | Type         | Description                      |
|---------------|--------------|----------------------------------|
| detail_id     | INT (PK, AI) | Row identifier                   |
| invoice_id    | INT (FK)     | Links to Sales                   |
| medicine_id   | INT (FK)     | Links to Inventory               |
| quantity_sold | INT          | How many units sold              |
| subtotal      | DECIMAL      | quantity × price                 |

---

## Key Features

### 1. Real-time Search (Inventory Tab)
Type in the search bar → the medicine table filters **instantly** using `.trace_add()` on a `StringVar`. No button needed.

### 2. Low Stock Alerts (Alerts Tab)
- Medicines with `stock_quantity < threshold` shown as colored alert cards
- **Critical** (≤ 5 units): dark red background
- **Low** (< 10 units): dark amber background
- **Expired** medicines listed in a separate table (highlighted red)
- Status indicator in the header updates automatically

### 3. Database Transactions (Billing Tab)
The `process_sale()` method in `Database` class uses a proper MySQL transaction:
```python
self.conn.start_transaction()
# 1. INSERT into Sales
# 2. INSERT into SalesDetails (for each item)
# 3. UPDATE Inventory stock_quantity (subtract)
# If ANY step fails → self.conn.rollback()
# All succeed → self.conn.commit()
```
This ensures **data integrity** — you can never have a sale recorded without stock being deducted, or vice versa.

### 4. Invoice Generation
After each sale, a formatted digital receipt is displayed showing:
- Invoice number, date, customer name
- Itemized list of medicines, quantities, and prices
- Total amount

---

## Topics Covered (For Viva / Exam)

| Topic              | Where Used                                      |
|--------------------|-------------------------------------------------|
| MySQL DDL          | `CREATE TABLE`, `FOREIGN KEY` constraints       |
| MySQL DML          | `INSERT`, `UPDATE`, `SELECT`, `DELETE`          |
| Transactions       | `start_transaction()`, `commit()`, `rollback()` |
| Joins              | Invoice details query (Sales + Inventory)       |
| CustomTkinter GUI  | All 4 tabs, forms, labels, entries, buttons     |
| Event-driven prog  | `trace_add()` for real-time search              |
| OOP / Classes      | `Database`, `InventoryTab`, `BillingTab` etc.   |
| Error Handling     | `try/except` around all DB operations           |

---

## Sample Viva Questions & Answers

**Q: Why do you use transactions for billing?**  
A: A sale involves updating multiple tables — Sales, SalesDetails, and Inventory. If the app crashes between these operations, the data would be inconsistent (money recorded but stock not deducted). A transaction ensures all-or-nothing: either everything succeeds and is committed, or everything rolls back.

**Q: What is a Foreign Key?**  
A: A foreign key is a column that references the primary key of another table. In SalesDetails, `invoice_id` references `Sales` and `medicine_id` references `Inventory`. This enforces referential integrity — you can't have a sales detail for an invoice that doesn't exist.

**Q: How does real-time search work?**  
A: A `StringVar` is attached to the search entry using `trace_add("write", callback)`. Every time the user types a character, the callback fires, runs a SQL `LIKE` query with the search term, and re-populates the Treeview widget.