import pytest

def test_notification_throttling(client):
    res = client.post("/v1/notifications/emit", json={
        "event_type": "contract_expiry",
        "object_id": "proj_123",
        "content": "Contract expiring soon."
    })
    assert res.status_code == 200
    
    # Second immediate throttle tests 429 native bounce mapping
    res = client.post("/v1/notifications/emit", json={
        "event_type": "contract_expiry",
        "object_id": "proj_123",
        "content": "Contract expiring soon."
    })
    assert res.status_code == 429
