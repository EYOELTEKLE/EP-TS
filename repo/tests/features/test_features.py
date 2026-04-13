import pytest

def test_feature_post(client):
    res = client.post("/v1/features/values", json={"metric_name": "activity", "value": 1.0})
    assert res.status_code == 200
    
    res = client.get("/v1/features/metrics")
    assert res.status_code == 200
    assert len(res.json()["data"]) >= 1
