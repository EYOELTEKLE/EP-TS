import pytest

def test_health_check(client):
    response = client.get("/health")
    assert response.status_code == 200

def test_login_lockout_constraints(client):
    client.post("/v1/users", json={"username": "cashier_test", "password": "xyz", "role": "cashier"})
    for _ in range(5):
        res = client.post("/v1/auth/login", json={"username": "cashier_test", "password": "WrongPassword!"})
        assert res.status_code == 401
    res = client.post("/v1/auth/login", json={"username": "cashier_test", "password": "AnyPassword!"})
    assert res.status_code == 403
