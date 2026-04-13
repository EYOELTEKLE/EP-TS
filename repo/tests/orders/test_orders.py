import pytest

def test_order_and_checkout_flow(client):
    res = client.post("/v1/orders", json={"lines": [{"product_id": 1, "quantity": 2}]})
    order_id = res.json()["id"]
    
    # Try underpayment finalize (10 is less than 90 bounds)
    client.post(f"/v1/orders/{order_id}/payments", json={"method": "cash", "amount": 10.0})
    res_fin = client.post(f"/v1/orders/{order_id}/finalize")
    assert res_fin.status_code == 400
    assert "Insufficient payment" in res_fin.json()["detail"]
    
    # Fulfill payment limits natively
    client.post(f"/v1/orders/{order_id}/payments", json={"method": "cash", "amount": 80.0})
    res_fin = client.post(f"/v1/orders/{order_id}/finalize")
    assert res_fin.status_code == 200
