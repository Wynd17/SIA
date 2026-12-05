import os, uuid, requests
from flask import Flask, jsonify, request
from shared.db import init_db, connect
from shared.http import error, require_demo_token
app=Flask(__name__)
INV=os.getenv("INVENTORY_URL","http://localhost:5002")
init_db("""
CREATE TABLE IF NOT EXISTS orders(
 order_id TEXT PRIMARY KEY, idempotency_key TEXT UNIQUE NOT NULL, customer_name TEXT NOT NULL,
 customer_email TEXT, delivery_address TEXT NOT NULL, status TEXT NOT NULL,
 total_amount NUMERIC(12,2) NOT NULL, transaction_reference TEXT UNIQUE NOT NULL
);
CREATE TABLE IF NOT EXISTS order_lines(
 id BIGSERIAL PRIMARY KEY, order_id TEXT NOT NULL REFERENCES orders(order_id),
 product_code TEXT NOT NULL, quantity INTEGER NOT NULL, unit_price NUMERIC(12,2) NOT NULL
);
""")
@app.get("/health")
def health(): return jsonify({"service":"Order Management","status":"ok"})
@app.post("/api/v1/orders")
def create_order():
    if not require_demo_token(): return error("UNAUTHORIZED","Bearer token required",401)
    d=request.get_json(silent=True) or {}; cust=d.get("customer") or {}; lines=d.get("lines") or []
    key=request.headers.get("Idempotency-Key") or d.get("idempotencyKey")
    if not key or not cust.get("fullName") or not cust.get("deliveryAddress") or not lines:
        return error("VALIDATION_ERROR","Idempotency-Key, customer name, delivery address and at least one line are required",400)
    with connect() as c:
        old=c.execute("SELECT order_id,status,total_amount,transaction_reference FROM orders WHERE idempotency_key=%s",(key,)).fetchone()
        if old: return jsonify({"orderId":old["order_id"],"status":old["status"],"totalAmount":float(old["total_amount"]),"transactionReference":old["transaction_reference"],"idempotentReplay":True}),200
    # POC supports one line per order to keep the cross-service transaction explicit.
    if len(lines)!=1: return error("POC_SCOPE","POC currently accepts one order line per request",422)
    line=lines[0]; code=line.get("productCode"); qty=line.get("quantity")
    if not code or type(qty) is not int or qty<=0: return error("INVALID_ORDER_LINE","A productCode and positive whole-number quantity are required",400)
    try:
        pr=requests.get(INV+"/api/v1/products",timeout=5); pr.raise_for_status()
        product=next((x for x in pr.json()["data"] if x["productCode"]==code),None)
        if not product: return error("PRODUCT_NOT_FOUND","Product not found",404)
        tx=str(uuid.uuid4())
        sr=requests.post(INV+"/api/v1/inventory/stock-deductions",json={"productCode":code,"quantity":qty,"transactionReference":tx},timeout=5)
        if sr.status_code!=200: return error("STOCK_REJECTED","Inventory service rejected the deduction",sr.status_code,sr.json())
    except requests.RequestException:
        return error("INVENTORY_UNAVAILABLE","Inventory service unavailable",503)
    order_id="ord_"+uuid.uuid4().hex[:12]
    total=round(float(product["unitPrice"])*qty,2)
    try:
        with connect() as c:
            c.execute("INSERT INTO orders(order_id,idempotency_key,customer_name,customer_email,delivery_address,status,total_amount,transaction_reference) VALUES(%s,%s,%s,%s,%s,'Processing',%s,%s)",(order_id,key,cust["fullName"],cust.get("email"),cust["deliveryAddress"],total,tx))
            c.execute("INSERT INTO order_lines(order_id,product_code,quantity,unit_price) VALUES(%s,%s,%s,%s)",(order_id,code,qty,product["unitPrice"]))
    except Exception:
        # Compensation is attempted using a unique reference. A failed compensation requires manual reconciliation.
        try: requests.post(INV+"/api/v1/inventory/stock-receipts",json={"productCode":code,"quantityReceived":qty,"transactionReference":"comp-"+tx},timeout=5)
        except requests.RequestException: pass
        return error("ORDER_PERSISTENCE_FAILED","Order could not be saved; stock compensation was attempted and must be checked",500,{"transactionReference":tx})
    return jsonify({"orderId":order_id,"status":"Processing","totalAmount":total,"transactionReference":tx,"lines":[{"productCode":code,"quantity":qty,"unitPrice":float(product["unitPrice"])}]}),201
@app.get("/api/v1/orders")
def list_orders():
    if not require_demo_token(): return error("UNAUTHORIZED","Bearer token required",401)
    with connect() as c:
        rows=c.execute('SELECT order_id AS "orderId", customer_name AS "customerName", status, total_amount AS "totalAmount" FROM orders ORDER BY order_id DESC LIMIT 100').fetchall()
    for row in rows: row["totalAmount"]=float(row["totalAmount"])
    return jsonify({"data":rows})
@app.get("/api/v1/orders/<oid>")
def get_order(oid):
    if not require_demo_token(): return error("UNAUTHORIZED","Bearer token required",401)
    with connect() as c:
        order=c.execute("SELECT order_id AS \"orderId\",customer_name AS \"customerName\",delivery_address AS \"deliveryAddress\",status,total_amount AS \"totalAmount\",transaction_reference AS \"transactionReference\" FROM orders WHERE order_id=%s",(oid,)).fetchone()
        if not order: return error("ORDER_NOT_FOUND","Order not found",404)
        lines=c.execute("SELECT product_code AS \"productCode\",quantity,unit_price AS \"unitPrice\" FROM order_lines WHERE order_id=%s",(oid,)).fetchall()
    order["totalAmount"]=float(order["totalAmount"]); order["lines"]=lines
    return jsonify(order)
if __name__=="__main__": app.run(host="0.0.0.0",port=int(os.getenv("PORT","5003")))
