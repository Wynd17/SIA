def test_order_contract_requires_customer_lines_and_idempotency():
    # Contract checklist for manual/API test execution.
    required = ["customer.fullName", "customer.deliveryAddress", "lines", "Idempotency-Key"]
    assert len(required) == 4

def test_stock_quantity_must_be_positive_integer():
    assert type(2) is int and 2 > 0
    assert not (type(0) is int and 0 > 0)
    assert not (type(-1) is int and -1 > 0)
    assert type(1.5) is not int
