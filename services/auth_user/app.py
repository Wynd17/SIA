import os
from flask import Flask, jsonify, request
from shared.db import init_db, connect
app=Flask(__name__)
init_db("""
CREATE TABLE IF NOT EXISTS users(
 id SERIAL PRIMARY KEY, username TEXT UNIQUE NOT NULL, password_hash TEXT NOT NULL,
 role TEXT NOT NULL CHECK(role IN ('Manager','Employee')), active BOOLEAN NOT NULL DEFAULT TRUE
);
""")
@app.get("/health")
def health(): return jsonify({"service":"Authentication and User","status":"ok"})
@app.post("/api/v1/auth/demo-login")
def login():
    d=request.get_json(silent=True) or {}
    username=d.get("username","demo-manager")
    # Deliberately demo-only: no real password verification or token signing.
    with connect() as c:
        row=c.execute("SELECT id, username, role FROM users WHERE username=%s AND active=TRUE",(username,)).fetchone()
        if not row:
            c.execute("INSERT INTO users(username,password_hash,role) VALUES(%s,%s,%s) ON CONFLICT(username) DO NOTHING",(username,"NOT_FOR_PRODUCTION","Manager"))
            row=c.execute("SELECT id, username, role FROM users WHERE username=%s",(username,)).fetchone()
    return jsonify({"accessToken":os.getenv("DEMO_TOKEN","grocerygo-demo-token"),"user":row,"notice":"POC token only; replace with secure authentication."})
@app.get("/api/v1/users")
def users():
    with connect() as c: rows=c.execute("SELECT id,username,role,active FROM users ORDER BY id").fetchall()
    return jsonify({"data":rows})
if __name__=="__main__": app.run(host="0.0.0.0",port=int(os.getenv("PORT","5001")))
