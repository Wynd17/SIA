import os, uuid, requests
from flask import Flask, jsonify, request
from shared.db import init_db, connect
from shared.http import error, require_demo_token
app=Flask(__name__)
INV=os.getenv("INVENTORY_URL","http://localhost:5002")
init_db("""
CREATE TABLE IF NOT EXISTS deliveries(
 delivery_id TEXT PRIMARY KEY, supplier_name TEXT NOT NULL, invoice_ref TEXT UNIQUE NOT NULL,
 status TEXT NOT NULL CHECK(status IN ('Recorded','Confirmed')), stock_receipt_reference TEXT UNIQUE
);
CREATE TABLE IF NOT EXISTS delivery_lines(
 id BIGSERIAL PRIMARY KEY, delivery_id TEXT NOT NULL REFERENCES deliveries(delivery_id),
 product_code TEXT NOT NULL, quantity_expected INTEGER NOT NULL, quantity_received INTEGER NOT NULL
);
""")
@app.get("/health")
def health(): return jsonify({"service":"Supplier and Delivery","status":"ok"})
@app.post("/api/v1/deliveries")
def create_delivery():
    if not require_demo_token(): return error("UNAUTHORIZED","Bearer token required",401)
    d=request.get_json(silent=True) or {}; lines=d.get("lines") or []
    if not d.get("supplierName") or not d.get("invoiceRef") or not lines: return error("VALIDATION_ERROR","supplierName, invoiceRef and lines are required",400)
    if len(lines)!=1: return error("POC_SCOPE","POC currently accepts one delivery line",422)
    line=lines[0]; code=line.get("productCode"); exp=line.get("quantityExpected"); rec=line.get("quantityReceived")
    if not code or type(exp) is not int or exp<=0 or type(rec) is not int or rec<=0 or rec>exp:
        return error("INVALID_DELIVERY_LINE","Valid productCode and positive received quantity not exceeding expected quantity are required",400)
    did="del_"+uuid.uuid4().hex[:12]
    try:
        with connect() as c:
            c.execute("INSERT INTO deliveries(delivery_id,supplier_name,invoice_ref,status) VALUES(%s,%s,%s,'Recorded')",(did,d["supplierName"],d["invoiceRef"]))
            c.execute("INSERT INTO delivery_lines(delivery_id,product_code,quantity_expected,quantity_received) VALUES(%s,%s,%s,%s)",(did,code,exp,rec))
    except Exception: return error("DELIVERY_CONFLICT","Invoice reference may already exist",409)
    return jsonify({"deliveryId":did,"status":"Recorded","message":"Delivery saved; stock has not yet increased."}),201
@app.get("/api/v1/deliveries")
def list_deliveries():
    if not require_demo_token(): return error("UNAUTHORIZED","Bearer token required",401)
    with connect() as c:
        rows=c.execute('SELECT delivery_id AS "deliveryId", supplier_name AS "supplierName", invoice_ref AS "invoiceRef", status FROM deliveries ORDER BY delivery_id DESC LIMIT 100').fetchall()
    return jsonify({"data":rows})
@app.post("/api/v1/deliveries/<did>/confirm")
def confirm(did):
    if not require_demo_token(): return error("UNAUTHORIZED","Bearer token required",401)
    with connect() as c:
        delivery=c.execute("SELECT * FROM deliveries WHERE delivery_id=%s FOR UPDATE",(did,)).fetchone()
        if not delivery: return error("DELIVERY_NOT_FOUND","Delivery not found",404)
        if delivery["status"]=="Confirmed": return error("ALREADY_CONFIRMED","Delivery has already been confirmed",409)
        line=c.execute("SELECT * FROM delivery_lines WHERE delivery_id=%s",(did,)).fetchone()
    ref="receipt-"+did
    try:
        res=requests.post(INV+"/api/v1/inventory/stock-receipts",json={"productCode":line["product_code"],"quantityReceived":line["quantity_received"],"transactionReference":ref},timeout=5)
        if res.status_code!=200: return error("STOCK_RECEIPT_FAILED","Inventory service rejected stock receipt",res.status_code,res.json())
    except requests.RequestException: return error("INVENTORY_UNAVAILABLE","Inventory service unavailable",503)
    with connect() as c:
        c.execute("UPDATE deliveries SET status='Confirmed',stock_receipt_reference=%s WHERE delivery_id=%s",(ref,did))
    return jsonify({"deliveryId":did,"status":"Confirmed","stockReceiptReference":ref,"inventoryResult":res.json()})
if __name__=="__main__": app.run(host="0.0.0.0",port=int(os.getenv("PORT","5004")))
