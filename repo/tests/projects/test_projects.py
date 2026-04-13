import pytest

def test_projects(client):
    res = client.post("/v1/projects", json={"name": "Incubation Idea"})
    assert res.status_code == 200
    pid = res.json()["id"]
    
    res = client.post(f"/v1/projects/{pid}/submit")
    assert res.status_code == 200
    assert res.json()["status"] == "submitted"
