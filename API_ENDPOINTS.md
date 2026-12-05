# POC API Endpoints

| Service | Method | Endpoint | Purpose |
|---|---|---|---|
| Auth/User | GET | `/health` | Health check |
| Auth/User | POST | `/api/v1/auth/demo-login` | Issue classroom demo token |
| Product/Inventory | GET | `/api/v1/products` | List active products |
| Product/Inventory | GET | `/api/v1/inventory/{productCode}` | Read stock |
| Product/Inventory | POST | `/api/v1/inventory/stock-deductions` | Deduct stock idempotently |
| Product/Inventory | POST | `/api/v1/inventory/stock-receipts` | Receive confirmed stock |
| Product/Inventory | GET | `/api/v1/reports/low-stock` | Low-stock list |
| Order Management | POST | `/api/v1/orders` | Create order and request stock deduction |
| Order Management | GET | `/api/v1/orders/{orderId}` | Retrieve order |
| Supplier/Delivery | POST | `/api/v1/deliveries` | Record received delivery |
| Supplier/Delivery | POST | `/api/v1/deliveries/{deliveryId}/confirm` | Confirm and increase stock |
| Reporting | GET | `/api/v1/reports/operations` | API-based operational summary |
