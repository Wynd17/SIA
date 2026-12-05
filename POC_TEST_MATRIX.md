# POC Test Matrix — Execute and record actual evidence

| ID | Scenario | Expected result | Evidence to capture |
|---|---|---|---|
| T01 | GET product catalog | 200; seeded products returned | Postman response |
| T02 | Create order with sufficient stock | 201; Processing; stock decreases by requested quantity | Order response + before/after stock |
| T03 | Repeat same order with same Idempotency-Key | Existing order returned; no second deduction | Both responses + stock |
| T04 | Order quantity exceeds stock | 409; no order created; stock unchanged | Error response + stock |
| T05 | Zero, negative or fractional quantity | 400; no stock change | Error response |
| T06 | Missing demo bearer token | 401 on protected order/delivery routes | Response |
| T07 | Record delivery | 201 Recorded; stock unchanged | Delivery response + stock |
| T08 | Confirm delivery | Confirmed; received quantity added once | Confirmation + stock |
| T09 | Confirm same delivery again | 409; no duplicate stock receipt | Response + stock |
| T10 | Reporting aggregation | Data retrieved through source APIs | Report response |

Important: this matrix defines expected behavior; it is not a record of tests already executed. Enter actual result, date, tester and evidence link after running each test.
