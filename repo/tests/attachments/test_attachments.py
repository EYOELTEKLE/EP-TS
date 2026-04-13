import pytest

def test_attachment_upload(client):
    files = {'file': ('test.pdf', b'fake pdf bytes mapped perfectly', 'application/pdf')}
    res = client.post("/v1/attachments", files=files)
    assert res.status_code == 200
    assert "fingerprint" in res.json()
    assert res.json()["file_size"] > 0
    
    # Unsupported failure format limits natively
    files2 = {'file': ('test.txt', b'hello text', 'text/plain')}
    res2 = client.post("/v1/attachments", files=files2)
    assert res2.status_code == 400
