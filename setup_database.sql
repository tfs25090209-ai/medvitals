-- ─────────────────────────────────────────────────────────────
--  MedVitals — MySQL Setup Script
--  Run this once in MySQL Workbench / phpMyAdmin / CLI
--  before launching the app.
-- ─────────────────────────────────────────────────────────────

CREATE DATABASE IF NOT EXISTS medvitals
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE medvitals;

-- ── Inventory ────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS Inventory (
    medicine_id    INT AUTO_INCREMENT PRIMARY KEY,
    name           VARCHAR(150)   NOT NULL,
    category       VARCHAR(80)    NOT NULL,
    stock_quantity INT            NOT NULL DEFAULT 0,
    price_per_unit DECIMAL(10,2)  NOT NULL,
    expiry_date    DATE           NOT NULL
);

-- ── Sales (invoice header) ───────────────────────────────────
CREATE TABLE IF NOT EXISTS Sales (
    invoice_id   INT AUTO_INCREMENT PRIMARY KEY,
    sale_date    DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP,
    total_amount DECIMAL(10,2)   NOT NULL DEFAULT 0
);

-- ── SalesDetails (line items) ────────────────────────────────
CREATE TABLE IF NOT EXISTS SalesDetails (
    detail_id     INT AUTO_INCREMENT PRIMARY KEY,
    invoice_id    INT            NOT NULL,
    medicine_id   INT            NOT NULL,
    quantity_sold INT            NOT NULL,
    subtotal      DECIMAL(10,2)  NOT NULL,
    FOREIGN KEY (invoice_id)  REFERENCES Sales(invoice_id)
        ON DELETE CASCADE,
    FOREIGN KEY (medicine_id) REFERENCES Inventory(medicine_id)
);

-- ─────────────────────────────────────────────────────────────
--  Sample Data (realistic Indian pharmacy inventory)
-- ─────────────────────────────────────────────────────────────
INSERT INTO Inventory (name, category, stock_quantity, price_per_unit, expiry_date)
VALUES
  ('Paracetamol 500mg',       'Analgesic',      200,  2.50, '2026-08-15'),
  ('Amoxicillin 250mg',       'Antibiotic',      45,  8.00, '2025-12-10'),
  ('Metformin 500mg',         'Antidiabetic',   120, 12.00, '2026-03-20'),
  ('Atorvastatin 10mg',       'Cardiovascular',  60, 15.50, '2026-07-01'),
  ('Omeprazole 20mg',         'Antacid',         80,  6.00, '2026-05-30'),
  ('Cetirizine 10mg',         'Antihistamine',   30,  3.50, '2025-11-25'),
  ('Azithromycin 500mg',      'Antibiotic',       8, 22.00, '2026-01-18'),  -- LOW STOCK
  ('Losartan 50mg',           'Cardiovascular',  15, 18.00, '2026-09-12'),
  ('Pantoprazole 40mg',       'Antacid',         55, 14.00, '2026-04-08'),
  ('Vitamin D3 60000 IU',     'Vitamin',        100,  9.50, '2026-12-31'),
  ('Ibuprofen 400mg',         'Analgesic',        5,  4.00, '2025-09-15'),  -- CRITICAL + near expiry
  ('Doxycycline 100mg',       'Antibiotic',       3, 11.00, '2024-06-01'),  -- EXPIRED + CRITICAL
  ('Amlodipine 5mg',          'Cardiovascular',  90, 10.00, '2026-10-22'),
  ('Aspirin 75mg',            'Analgesic',       75,  1.50, '2027-02-14'),
  ('Montelukast 10mg',        'Respiratory',     22, 16.00, '2026-08-05'),
  ('Levothyroxine 50mcg',     'Thyroid',         40, 13.00, '2026-06-18'),
  ('Metoprolol 25mg',         'Cardiovascular',  50, 12.50, '2026-11-30'),
  ('Rabeprazole 20mg',        'Antacid',          7, 18.00, '2026-03-15'),  -- LOW STOCK
  ('Folic Acid 5mg',          'Vitamin',        150,  2.00, '2027-01-01'),
  ('Hydrochlorothiazide 25mg','Diuretic',        35,  8.50, '2026-07-20');

-- ─────────────────────────────────────────────────────────────
--  Verify
-- ─────────────────────────────────────────────────────────────
SELECT
    medicine_id,
    name,
    category,
    stock_quantity,
    CONCAT('₹', price_per_unit) AS price,
    expiry_date,
    CASE
        WHEN expiry_date < CURDATE() THEN '🔴 EXPIRED'
        WHEN stock_quantity < 5      THEN '🔴 CRITICAL'
        WHEN stock_quantity < 10     THEN '🟡 LOW STOCK'
        ELSE '🟢 OK'
    END AS status
FROM Inventory
ORDER BY status, name;