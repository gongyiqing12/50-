import os
from pathlib import Path

from core.okx_client import OKXClient


def test_client_reads_env_from_project_root_when_cwd_changes(monkeypatch, tmp_path):
    repo_root = Path(__file__).resolve().parents[1]
    dotenv_path = repo_root / ".env"
    original_content = dotenv_path.read_text(encoding="utf-8") if dotenv_path.exists() else None

    try:
        dotenv_path.write_text(
            "OKX_API_KEY=from-root\n"
            "OKX_SECRET_KEY=secret-root\n"
            "OKX_PASSPHRASE=pass-root\n"
            "OKX_FLAG=0\n",
            encoding="utf-8",
        )
        monkeypatch.chdir(tmp_path)
        for key in ["OKX_API_KEY", "OKX_SECRET_KEY", "OKX_PASSPHRASE", "OKX_FLAG"]:
            os.environ.pop(key, None)

        client = OKXClient()

        assert client.api_key == "from-root"
        assert client.secret_key == "secret-root"
        assert client.passphrase == "pass-root"
        assert client.flag == 0
    finally:
        if original_content is None:
            dotenv_path.unlink(missing_ok=True)
        else:
            dotenv_path.write_text(original_content, encoding="utf-8")
        for key in ["OKX_API_KEY", "OKX_SECRET_KEY", "OKX_PASSPHRASE", "OKX_FLAG"]:
            os.environ.pop(key, None)


def test_get_requests_use_empty_body_for_signing(monkeypatch):
    client = OKXClient(api_key="a", secret_key="b", passphrase="c", flag=0)
    captured = {}

    def fake_sign(method, path, body, timestamp):
        captured["body"] = body
        return "signed"

    class FakeResponse:
        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

        def read(self):
            return b'{"code":"0"}'

    def fake_urlopen(req, timeout=20):
        captured["method"] = req.get_method()
        captured["data"] = req.data
        captured["headers"] = dict(req.header_items())
        return FakeResponse()

    monkeypatch.setattr(client, "_sign", fake_sign)
    monkeypatch.setattr("core.okx_client.request.urlopen", fake_urlopen)

    client._request("GET", "/api/v5/account/balance")

    assert captured["body"] == ""
    assert captured["data"] is None
    assert "Content-Type" not in captured["headers"]


def test_get_request_with_params_and_signed_flag(monkeypatch):
    client = OKXClient(api_key="a", secret_key="b", passphrase="c", flag=0)
    captured = {}

    def fake_sign(method, path, body, timestamp):
        captured["method"] = method
        captured["path"] = path
        captured["body"] = body
        return "signed"

    class FakeResponse:
        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

        def read(self):
            return b'[]'

    def fake_urlopen(req, timeout=20):
        captured["headers"] = dict(req.header_items())
        captured["data"] = req.data
        return FakeResponse()

    monkeypatch.setattr(client, "_sign", fake_sign)
    monkeypatch.setattr("core.okx_client.request.urlopen", fake_urlopen)

    client._request("GET", "/api/v5/account/positions", params={"instType": "SWAP"}, signed=True)

    assert captured["method"] == "GET"
    assert captured["path"] == "/api/v5/account/positions?instType=SWAP"
    assert captured["body"] == ""
    assert captured["data"] is None
    headers_lower = {k.lower(): v for k, v in captured["headers"].items()}
    assert headers_lower["ok-access-sign"] == "signed"

    client._request("GET", "/api/v5/market/ticker", params={"instId": "BTC-USDT-SWAP"}, signed=False)
    headers_lower = {k.lower(): v for k, v in captured["headers"].items()}
    assert "ok-access-sign" not in headers_lower


def test_request_returns_data_array_when_okx_code_zero(monkeypatch):
    client = OKXClient(api_key="a", secret_key="b", passphrase="c", flag=0)

    class FakeResponse:
        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

        def read(self):
            return b'{"code":"0","msg":"OK","data":[{"foo":"bar"}]}'

    def fake_urlopen(req, timeout=20):
        return FakeResponse()

    monkeypatch.setattr("core.okx_client.request.urlopen", fake_urlopen)

    result = client._request("GET", "/api/v5/account/balance", signed=True)
    assert result == [{"foo": "bar"}]


def test_live_order_error_is_explained_for_permission_denied():
    client = OKXClient(api_key="a", secret_key="b", passphrase="c", flag=0)
    response = client._format_error_response(403, "error code: 1010\n")

    assert "权限" in response["message"] or "permission" in response["message"].lower()


def test_place_order_returns_http_error_when_live_request_is_forbidden(monkeypatch):
    client = OKXClient(api_key="a", secret_key="b", passphrase="c", flag=0)

    def fake_request(*args, **kwargs):
        return {"status": "http_error", "code": 403, "message": "forbidden"}

    monkeypatch.setattr(client, "_request", fake_request)

    response = client.place_order("BTC-USDT-SWAP", "sell", 1.0, 100.0)

    assert response["status"] == "http_error"
    assert response["code"] == 403
    assert response["message"] == "forbidden"
