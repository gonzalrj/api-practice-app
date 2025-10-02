from fastapi.testclient import TestClient

from app.config import settings
from app.main import app

client = TestClient(app)

API_KEY = settings.API_KEY
HEADERS = {"X-API-Key": API_KEY}

def test_root_and_docs():
    r = client.get("/", headers=HEADERS)
    assert r.status_code == 200
    assert "docs" in r.json()

def test_create_user_and_get():
    payload = {"email": "testuser@example.com", "full_name": "Test User", "password": "pass123"}
    r = client.post("/v1/users", json=payload, headers=HEADERS)
    assert r.status_code == 201
    uid = r.json()["id"]
    r2 = client.get(f"/v1/users/{uid}", headers=HEADERS)
    assert r2.status_code == 200
    assert r2.json()["email"] == "testuser@example.com"

def test_product_crud_and_list():
    p = {"sku": "TST-001", "name": "Test Product", "price": 19.9, "stock": 10}
    r = client.post("/v1/products", json=p, headers=HEADERS)
    assert r.status_code == 201
    pid = r.json()["id"]
    r2 = client.get(f"/v1/products/{pid}", headers=HEADERS)
    assert r2.status_code == 200
    assert r2.json()["sku"] == "TST-001"
    r3 = client.get("/v1/products", headers=HEADERS)
    assert r3.status_code == 200
    assert "items" in r3.json()

def test_create_order():
    # create user
    u = {"email": "orderuser@example.com", "full_name": "Order User", "password": "x"}
    ru = client.post("/v1/users", json=u, headers=HEADERS)
    user_id = ru.json()["id"]
    # create product
    p = {"sku": "ORD-001", "name": "Order Product", "price": 5.0, "stock": 3}
    rp = client.post("/v1/products", json=p, headers=HEADERS)
    pid = rp.json()["id"]
    # create order - valid
    order_payload = [{"product_id": pid, "quantity": 2}]
    ro = client.post(f"/v1/users/{user_id}/orders", json=order_payload, headers=HEADERS)
    assert ro.status_code == 201
    assert "order_id" in ro.json()