import pytest

def test_after_sales_limits(client):
    res = client.post("/v1/orders", json={"lines": []})
    order_id = res.json()["id"]
    
    res = client.post("/v1/refunds", json={"origin_order_id": order_id, "idempotency_key": "abc-1", "refund_amount": 200.0})
    assert res.status_code == 400
    
    res = client.post("/v1/refunds", json={"origin_order_id": order_id, "idempotency_key": "abc-2", "refund_amount": 50.0})
    assert res.status_code == 200
    
    res = client.post("/v1/refunds", json={"origin_order_id": order_id, "idempotency_key": "abc-2", "refund_amount": 50.0})
    assert res.status_code == 409
