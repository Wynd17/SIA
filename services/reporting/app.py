import os, requests
from flask import Flask, jsonify
from shared.db import init_db
from shared.http import error
app=Flask(__name__)
URLS={"inventory":os.getenv("INVENTORY_URL","http://localhost:5002"),"orders":os.getenv("ORDER_URL","http://localhost:5003"),"deliveries":os.getenv("DELIVERY_URL","http://localhost:5004")}
init_db("CREATE TABLE IF NOT EXISTS report_runs(id BIGSERIAL PRIMARY KEY, report_name TEXT NOT NULL, created_at TIMESTAMPTZ NOT NULL DEFAULT NOW());")
@app.get("/health")
def health(): return jsonify({"service":"Reporting","status":"ok"})
@app.get("/api/v1/reports/operations")
def operations():
    data={}; failures={}
    for key,url in URLS.items():
        endpoint={"inventory":"/api/v1/products","orders":"/api/v1/orders","deliveries":"/api/v1/deliveries"}[key]
        try:
            r=requests.get(url+endpoint,headers={"Authorization":"Bearer grocerygo-demo-token"},timeout=4)
            if r.status_code==404 and key in ("orders","deliveries"): data[key]=[]
            else: r.raise_for_status(); data[key]=r.json().get("data",[])
        except requests.RequestException: failures[key]="Source service unavailable"
    if failures: return jsonify({"warning":"Partial report; some source services were unavailable","data":data,"unavailableSources":failures}),206
    return jsonify({"data":data,"source":"Retrieved through owning service APIs"})
if __name__=="__main__": app.run(host="0.0.0.0",port=int(os.getenv("PORT","5005")))
