from flask import jsonify, request

def error(code, message, status, details=None):
    return jsonify({"error":{"code":code,"message":message,"details":details or {}}}), status

def require_demo_token():
    # POC-only authentication stub. Replace with signed JWT verification before production.
    token = request.headers.get("Authorization", "").removeprefix("Bearer ").strip()
    return token == "grocerygo-demo-token"
