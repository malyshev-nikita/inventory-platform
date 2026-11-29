import uuid


def _new_sku() -> str:
    return f"SKU-{uuid.uuid4().hex[:8]}"


def _create(client, quantity: int = 10) -> dict:
    response = client.post(
        "/items", json={"sku": _new_sku(), "name": "Brick M150", "quantity": quantity}
    )
    assert response.status_code == 201, response.text
    return response.json()


def test_health_and_readiness(client):
    assert client.get("/healthz").json() == {"status": "ok"}
    assert client.get("/readyz").status_code == 200


def test_create_and_get_item(client):
    item = _create(client, quantity=5)
    response = client.get(f"/items/{item['id']}")
    assert response.status_code == 200
    assert response.json()["quantity"] == 5


def test_duplicate_sku_is_rejected(client):
    sku = _new_sku()
    body = {"sku": sku, "name": "Cement 50kg", "quantity": 1}
    assert client.post("/items", json=body).status_code == 201
    assert client.post("/items", json=body).status_code == 409


def test_negative_quantity_is_rejected(client):
    response = client.post("/items", json={"sku": _new_sku(), "name": "X", "quantity": -1})
    assert response.status_code == 422


def test_stock_adjustment(client):
    item = _create(client, quantity=10)
    response = client.post(f"/items/{item['id']}/adjust", json={"delta": -4})
    assert response.status_code == 200
    assert response.json()["quantity"] == 6


def test_stock_cannot_go_below_zero(client):
    item = _create(client, quantity=2)
    response = client.post(f"/items/{item['id']}/adjust", json={"delta": -3})
    assert response.status_code == 409
    assert client.get(f"/items/{item['id']}").json()["quantity"] == 2


def test_missing_item_returns_404(client):
    assert client.get("/items/999999").status_code == 404


def test_delete_item(client):
    item = _create(client)
    assert client.delete(f"/items/{item['id']}").status_code == 204
    assert client.get(f"/items/{item['id']}").status_code == 404


def test_metrics_use_route_templates(client):
    item = _create(client)
    client.get(f"/items/{item['id']}")
    body = client.get("/metrics").text
    assert 'path="/items/{item_id}"' in body
    assert f'path="/items/{item["id"]}"' not in body
