-- 1. Таблица: Склады
CREATE TABLE warehouses (
    warehouse_id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL UNIQUE,
    manager_name VARCHAR(100) NOT NULL,
    address TEXT,
    created_at DATE DEFAULT CURRENT_DATE
);

-- 2. Таблица: Должности
CREATE TABLE positions (
    position_id SERIAL PRIMARY KEY,
    title VARCHAR(100) NOT NULL UNIQUE
);

-- 3. Таблица: Персонал склада
CREATE TABLE staff (
    staff_id SERIAL PRIMARY KEY,
    inn CHAR(12) NOT NULL UNIQUE CHECK (LENGTH(inn) = 12 AND inn ~ '^[0-9]+$'),
    full_name VARCHAR(150) NOT NULL,
    position_id INT NOT NULL REFERENCES positions(position_id) ON DELETE RESTRICT,
    warehouse_id INT NOT NULL REFERENCES warehouses(warehouse_id) ON DELETE CASCADE,
    hired_at DATE DEFAULT CURRENT_DATE
);

-- 4. Таблица: Товары
CREATE TABLE products (
    product_id SERIAL PRIMARY KEY,
    name VARCHAR(200) NOT NULL UNIQUE,
    unit VARCHAR(20) DEFAULT 'шт' CHECK (unit IN ('шт', 'кг', 'л', 'м', 'упак'))
);

-- 5. Таблица: Приходные накладные
CREATE TABLE receipts (
    receipt_id SERIAL PRIMARY KEY,
    warehouse_id INT NOT NULL REFERENCES warehouses(warehouse_id) ON DELETE CASCADE,
    receipt_number VARCHAR(50) NOT NULL UNIQUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 6. Таблица: Состав приходной накладной
CREATE TABLE receipt_items (
    receipt_item_id SERIAL PRIMARY KEY,
    receipt_id INT NOT NULL REFERENCES receipts(receipt_id) ON DELETE CASCADE,
    product_id INT NOT NULL REFERENCES products(product_id) ON DELETE RESTRICT,
    quantity DECIMAL(10, 3) NOT NULL CHECK (quantity > 0),
    price_per_unit DECIMAL(12, 2) NOT NULL CHECK (price_per_unit >= 0)
);

-- 7. Таблица: Расходные накладные
CREATE TABLE expenses (
    expense_id SERIAL PRIMARY KEY,
    warehouse_id INT NOT NULL REFERENCES warehouses(warehouse_id) ON DELETE CASCADE,
    expense_number VARCHAR(50) NOT NULL UNIQUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 8. Таблица: Состав расходной накладной
CREATE TABLE expense_items (
    expense_item_id SERIAL PRIMARY KEY,
    expense_id INT NOT NULL REFERENCES expenses(expense_id) ON DELETE CASCADE,
    product_id INT NOT NULL REFERENCES products(product_id) ON DELETE RESTRICT,
    quantity DECIMAL(10, 3) NOT NULL CHECK (quantity > 0),
    price_per_unit DECIMAL(12, 2) NOT NULL CHECK (price_per_unit >= 0)
);

-- 9. Таблица: Остатки на складах (денормализованная)
CREATE TABLE stock_balance (
    warehouse_id INT NOT NULL REFERENCES warehouses(warehouse_id) ON DELETE CASCADE,
    product_id INT NOT NULL REFERENCES products(product_id) ON DELETE CASCADE,
    total_received DECIMAL(15, 3) DEFAULT 0,
    total_expensed DECIMAL(15, 3) DEFAULT 0,
    current_balance DECIMAL(15, 3) GENERATED ALWAYS AS (total_received - total_expensed) STORED,
    PRIMARY KEY (warehouse_id, product_id)
);

-- Индексы
CREATE INDEX idx_staff_warehouse ON staff(warehouse_id);
CREATE INDEX idx_receipt_items_product ON receipt_items(product_id);
CREATE INDEX idx_expense_items_product ON expense_items(product_id);
CREATE INDEX idx_receipts_date ON receipts(created_at);
CREATE INDEX idx_expenses_date ON expenses(created_at);
CREATE INDEX idx_stock_balance_warehouse ON stock_balance(warehouse_id);
CREATE INDEX idx_stock_balance_product ON stock_balance(product_id);

-- Представления (VIEW)

-- VIEW 1: Список складов
CREATE VIEW warehouse_list AS
SELECT warehouse_id, name, manager_name, address, created_at
FROM warehouses;

-- VIEW 2: Движение товаров (приход + расход)
CREATE VIEW product_movements AS
SELECT 
    'приход'::TEXT AS operation_type,
    r.created_at AS operation_date,
    w.name AS warehouse_name,
    p.name AS product_name,
    ri.quantity,
    ri.price_per_unit,
    ri.quantity * ri.price_per_unit AS total_amount
FROM receipt_items ri
JOIN receipts r ON ri.receipt_id = r.receipt_id
JOIN warehouses w ON r.warehouse_id = w.warehouse_id
JOIN products p ON ri.product_id = p.product_id

UNION ALL

SELECT 
    'расход'::TEXT AS operation_type,
    e.created_at AS operation_date,
    w.name AS warehouse_name,
    p.name AS product_name,
    ei.quantity,
    ei.price_per_unit,
    ei.quantity * ei.price_per_unit AS total_amount
FROM expense_items ei
JOIN expenses e ON ei.expense_id = e.expense_id
JOIN warehouses w ON e.warehouse_id = w.warehouse_id
JOIN products p ON ei.product_id = p.product_id;

-- VIEW 3: Товары с приходом > 100 единиц
CREATE VIEW high_volume_products AS
SELECT 
    p.product_id,
    p.name AS product_name,
    SUM(ri.quantity) AS total_received
FROM receipt_items ri
JOIN products p ON ri.product_id = p.product_id
GROUP BY p.product_id, p.name
HAVING SUM(ri.quantity) > 100;

-- Триггерные функции и триггеры

-- Функция и триггер для прихода
CREATE OR REPLACE FUNCTION update_stock_on_receipt()
RETURNS TRIGGER AS $$
DECLARE
    v_warehouse_id INT;
BEGIN
    SELECT warehouse_id INTO v_warehouse_id
    FROM receipts
    WHERE receipt_id = NEW.receipt_id;

    INSERT INTO stock_balance (warehouse_id, product_id, total_received)
    VALUES (v_warehouse_id, NEW.product_id, NEW.quantity)
    ON CONFLICT (warehouse_id, product_id)
    DO UPDATE SET total_received = stock_balance.total_received + NEW.quantity;

    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_receipt_item_insert
AFTER INSERT ON receipt_items
FOR EACH ROW EXECUTE FUNCTION update_stock_on_receipt();

-- Функция и триггер для расхода
CREATE OR REPLACE FUNCTION update_stock_on_expense()
RETURNS TRIGGER AS $$
DECLARE
    v_warehouse_id INT;
BEGIN
    SELECT warehouse_id INTO v_warehouse_id
    FROM expenses
    WHERE expense_id = NEW.expense_id;

    INSERT INTO stock_balance (warehouse_id, product_id, total_expensed)
    VALUES (v_warehouse_id, NEW.product_id, NEW.quantity)
    ON CONFLICT (warehouse_id, product_id)
    DO UPDATE SET total_expensed = stock_balance.total_expensed + NEW.quantity;

    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_expense_item_insert
AFTER INSERT ON expense_items
FOR EACH ROW EXECUTE FUNCTION update_stock_on_expense();