# GroceryGo Proof of Concept (POC) — Source Package

## Architecture implemented
Five independent Flask REST services and five PostgreSQL databases:
1. Authentication and User → UserDB (port 5001)
2. Product and Inventory → ProductInventoryDB (port 5002)
3. Order Management → OrderDB (port 5003)
4. Supplier and Delivery → SupplierDeliveryDB (port 5004)
5. Reporting → ReportingDB (port 5005)

Services communicate through versioned REST/JSON APIs. No service connects directly to another service's database. Product and Inventory is the sole owner of stock quantities.

## Prerequisites
Docker Desktop with Docker Compose v2.

## Run
From this directory:
```bash
docker compose up --build
```
Wait until containers are healthy. Service health checks:
- http://localhost:5001/health
- http://localhost:5002/health
- http://localhost:5003/health
- http://localhost:5004/health
- http://localhost:5005/health

Demo token for protected POC routes: `grocerygo-demo-token`.
This is a fixed demonstration token only. Never use it outside a local classroom POC.

## Example workflow
1. List products:
```bash
curl http://localhost:5002/api/v1/products
```
2. Create an order (single line in this POC):
```bash
curl -X POST http://localhost:5003/api/v1/orders \
 -H "Content-Type: application/json" -H "Authorization: Bearer grocerygo-demo-token" \
 -H "Idempotency-Key: order-demo-001" \
 -d '{"customer":{"fullName":"Sample Customer","email":"customer@example.test","deliveryAddress":"Quezon City"},"lines":[{"productCode":"GRO-001","quantity":2}]}'
```
3. Check stock:
```bash
curl http://localhost:5002/api/v1/inventory/GRO-001
```
4. Record a supplier delivery:
```bash
curl -X POST http://localhost:5004/api/v1/deliveries \
 -H "Content-Type: application/json" -H "Authorization: Bearer grocerygo-demo-token" \
 -d '{"supplierName":"Sample Supplier","invoiceRef":"INV-POC-001","lines":[{"productCode":"GRO-001","quantityExpected":10,"quantityReceived":9}]}'
```
5. Confirm delivery using the returned deliveryId:
```bash
curl -X POST http://localhost:5004/api/v1/deliveries/DELIVERY_ID/confirm \
 -H "Authorization: Bearer grocerygo-demo-token"
```
6. Reporting reads data through service APIs:
```bash
curl http://localhost:5005/api/v1/reports/operations
```

## Implemented scope
- Five service processes and five distinct PostgreSQL databases.
- Product listing, inventory lookup, low-stock query.
- Stock deduction with row locking, non-negative stock constraint, and unique transaction reference.
- Order creation with required fields, one-line POC limit, idempotency key, stock API call, and order persistence.
- Delivery recording and confirmation; stock receipt occurs only after confirmation.
- Reporting API aggregation through service APIs.
- Health endpoints and structured JSON errors.

## Limitations — disclose in Deliverable 6
- Authentication is a demonstration stub with a fixed token. It is NOT production JWT, password verification, or complete RBAC.
- The POC accepts one order line and one delivery line per transaction to keep the demonstration focused.
- Cross-service workflows use synchronous REST. A stock deduction can succeed before OrderDB persistence fails; the code attempts a compensating receipt, but production-grade saga recovery/reconciliation and durable outbox processing are not implemented.
- Supplier delivery and customer order workflows are demonstration endpoints, not a complete storefront/manager UI.
- No payment gateway, SMS provider, direct supplier API, or automated delivery-partner integration is implemented.
- Add migrations, secure secrets, signed tokens, role policies, audit logs, rate limiting, TLS, robust retry policies, reconciliation jobs, monitoring and automated tests before production.
- The Compose credentials are local development examples only; replace them and store secrets securely.

## Reset local demonstration data
```bash
docker compose down -v
```
WARNING: this removes all five local database volumes and their data.
