import os
from flask import Flask, jsonify, request
from shared.db import init_db, connect
from shared.http import error
app=Flask(__name__)
init_db("""
CREATE TABLE IF NOT EXISTS products(
 product_code TEXT PRIMARY KEY, name TEXT NOT NULL, category_name TEXT NOT NULL,
 unit_price NUMERIC(12,2) NOT NULL CHECK(unit_price>=0),
 quantity_on_hand INTEGER NOT NULL CHECK(quantity_on_hand>=0),
 reorder_level INTEGER NOT NULL DEFAULT 0 CHECK(reorder_level>=0), is_active BOOLEAN NOT NULL DEFAULT TRUE
);
CREATE TABLE IF NOT EXISTS stock_transactions(
 id BIGSERIAL PRIMARY KEY, transaction_reference TEXT UNIQUE NOT NULL,
 product_code TEXT NOT NULL REFERENCES products(product_code), quantity INTEGER NOT NULL,
 transaction_type TEXT NOT NULL CHECK(transaction_type IN ('DEDUCTION','RECEIPT'))
);
INSERT INTO products(product_code,name,category_name,unit_price,quantity_on_hand,reorder_level)
VALUES ('GRO-001','Rice 1kg','Household',65.00,20,5),
       ('GRO-002','Cooking Oil 1L','Household',110.00,12,3)
ON CONFLICT(product_code) DO NOTHING;
""")
@app.get("/health")
def health(): return jsonify({"service":"Product and Inventory","status":"ok"})
@app.get("/api/v1/products")
def products():
    with connect() as c: rows=c.execute("SELECT product_code AS \"productCode\",name,category_name AS \"categoryName\",unit_price AS \"unitPrice\",quantity_on_hand AS \"quantityOnHand\",reorder_level AS \"reorderLevel\" FROM products WHERE is_active=TRUE ORDER BY product_code").fetchall()
    return jsonify({"data":rows})
@app.get("/api/v1/inventory/<code>")
def inventory(code):
    with connect() as c: row=c.execute("SELECT product_code AS \"productCode\",quantity_on_hand AS \"quantityOnHand\",reorder_level AS \"reorderLevel\" FROM products WHERE product_code=%s AND is_active=TRUE",(code,)).fetchone()
    if not row: return error("PRODUCT_NOT_FOUND","Product not found",404)
    return jsonify(row)
def stock_change(d, kind):
    code=d.get("productCode"); qty=d.get("quantity") if kind=="DEDUCTION" else d.get("quantityReceived")
    ref=d.get("transactionReference")
    if not code or not ref or type(qty) is not int or qty<=0:
        return error("VALIDATION_ERROR","productCode, transactionReference and positive whole-number quantity are required",400)
    with connect() as c:
        prior=c.execute("SELECT transaction_reference FROM stock_transactions WHERE transaction_reference=%s",(ref,)).fetchone()
        if prior: return error("DUPLICATE_TRANSACTION","Transaction reference already processed",409)
        row=c.execute("SELECT quantity_on_hand FROM products WHERE product_code=%s AND is_active=TRUE FOR UPDATE",(code,)).fetchone()
        if not row: return error("PRODUCT_NOT_FOUND","Product not found",404)
        if kind=="DEDUCTION" and row["quantity_on_hand"]<qty:
            return error("INSUFFICIENT_STOCK","Insufficient stock",409,{"available":row["quantity_on_hand"]})
        delta=-qty if kind=="DEDUCTION" else qty
        updated=c.execute("UPDATE products SET quantity_on_hand=quantity_on_hand+%s WHERE product_code=%s RETURNING quantity_on_hand",(delta,code)).fetchone()
        c.execute("INSERT INTO stock_transactions(transaction_reference,product_code,quantity,transaction_type) VALUES(%s,%s,%s,%s)",(ref,code,qty,kind))
    return jsonify({"productCode":code,"quantityOnHand":updated["quantity_on_hand"],"transactionReference":ref,"transactionType":kind})
@app.post("/api/v1/inventory/stock-deductions")
def deduct(): return stock_change(request.get_json(silent=True) or {},"DEDUCTION")
@app.post("/api/v1/inventory/stock-receipts")
def receive(): return stock_change(request.get_json(silent=True) or {},"RECEIPT")
@app.get("/api/v1/reports/low-stock")
def low_stock():
    with connect() as c: rows=c.execute("SELECT product_code AS \"productCode\",name,quantity_on_hand AS \"quantityOnHand\",reorder_level AS \"reorderLevel\" FROM products WHERE quantity_on_hand<=reorder_level AND is_active=TRUE").fetchall()
    return jsonify({"data":rows})
if __name__=="__main__": app.run(host="0.0.0.0",port=int(os.getenv("PORT","5002")))
