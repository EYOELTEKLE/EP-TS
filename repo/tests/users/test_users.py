import pytest

def test_user_management(client):
    res = client.post("/v1/users", json={"username": "admin_user", "password": "xyz", "role": "admin"})
    assert res.status_code == 200
    uid = res.json()["id"]

    res = client.get("/v1/users")
    assert len(res.json()) >= 1
    
    # RBAC Failure constraint
    res = client.patch(f"/v1/users/{uid}/role", json={"role": "manager"})
    assert res.status_code == 401 # No token provided
    
    res = client.patch(f"/v1/users/{uid}/role", json={"role": "manager"}, headers={"Authorization": "Bearer nonadmin"})
    assert res.status_code == 401

    res = client.patch(f"/v1/users/{uid}/role", json={"role": "manager"}, headers={"Authorization": "Bearer admin_user"})
    assert res.status_code == 200
    assert res.json()["role"] == "manager"
