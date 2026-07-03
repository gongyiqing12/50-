from web.app import create_app


def test_web_app_endpoints():
    app = create_app()
    client = app.test_client()

    response = client.get("/status")
    assert response.status_code == 200
    assert response.is_json
    assert response.get_json()["mode"] in {"live", "mock"}

    response = client.get("/balance")
    assert response.status_code == 200
    assert response.is_json
    assert "balance" in response.get_json()

    response = client.get("/positions")
    assert response.status_code == 200
    assert response.is_json
    assert "positions" in response.get_json()
