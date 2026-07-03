from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib import error, parse, request


class OKXClient:
    """OKX 客户端抽象，支持模拟盘和实盘切换。"""

    def __init__(
        self,
        api_key: str = "",
        secret_key: str = "",
        passphrase: str = "",
        flag: int | None = None,
        live_only: bool = False,
    ) -> None:
        project_root = Path(__file__).resolve().parents[1]
        env_path = project_root / ".env"
        if env_path.exists():
            for raw_line in env_path.read_text(encoding="utf-8").splitlines():
                line = raw_line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                env_key, env_value = line.split("=", 1)
                os.environ.setdefault(env_key.strip(), env_value.strip())

        self.api_key = (api_key or os.getenv("OKX_API_KEY", "")).strip()
        self.secret_key = (secret_key or os.getenv("OKX_SECRET_KEY", "")).strip()
        self.passphrase = (passphrase or os.getenv("OKX_PASSPHRASE", "")).strip()
        env_flag = os.getenv("OKX_FLAG", "1")
        self.flag = int(env_flag) if flag is None else int(flag)
        self.live_only = live_only

        has_full_credentials = all([self.api_key, self.secret_key, self.passphrase])
        if self.live_only and not has_full_credentials:
            raise ValueError("实盘模式需要配置 OKX_API_KEY、OKX_SECRET_KEY 和 OKX_PASSPHRASE")
        self.mock_mode = False if self.live_only else self.flag != 0 or not has_full_credentials

    def get_account_balance(self) -> float:
        if self.mock_mode:
            return 60.0
        return 0.0

    def _sign(self, method: str, path: str, body: str, timestamp: str) -> str:
        prehash = f"{timestamp}{method}{path}{body}"
        digest = hmac.new(self.secret_key.encode("utf-8"), prehash.encode("utf-8"), hashlib.sha256).digest()
        return base64.b64encode(digest).decode("utf-8")

    def _format_error_response(self, status_code: int, body: str) -> dict[str, Any]:
        lower_body = body.lower()
        if "1010" in lower_body or "permission" in lower_body or "forbidden" in lower_body:
            return {
                "status": "http_error",
                "code": status_code,
                "message": "OKX 返回 403，通常表示 API Key 权限不足、合约权限未开启或 IP 受限",
                "raw_body": body,
            }
        return {"status": "http_error", "code": status_code, "raw_body": body}

    def _request(
        self,
        method: str,
        path: str,
        payload: dict[str, Any] | None = None,
        params: dict[str, Any] | None = None,
        signed: bool = True,
    ) -> dict[str, Any]:
        if self.mock_mode:
            return {"status": "mocked"}

        query = ""
        if params:
            query = parse.urlencode({k: str(v) for k, v in params.items() if v is not None})
        full_path = f"{path}?{query}" if query else path
        url = f"https://www.okx.com{full_path}"

        timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"
        body = ""
        request_data = None
        if payload is not None:
            body = json.dumps(payload, separators=(",", ":"))
            request_data = body.encode("utf-8")

        headers: dict[str, str] = {}
        if signed:
            headers = {
                "OK-ACCESS-KEY": self.api_key,
                "OK-ACCESS-TIMESTAMP": timestamp,
                "OK-ACCESS-PASSPHRASE": self.passphrase,
            }
            sign = self._sign(method, full_path, body, timestamp)
            headers["OK-ACCESS-SIGN"] = sign

        if request_data is not None:
            headers["Content-Type"] = "application/json"

        headers.setdefault("User-Agent", "Mozilla/5.0")
        req = request.Request(url=url, data=request_data, headers=headers, method=method)
        try:
            with request.urlopen(req, timeout=20) as response:
                text = response.read().decode("utf-8")
                body = json.loads(text)
                if isinstance(body, dict):
                    code = str(body.get("code", ""))
                    if code in {"0", "00000"} and "data" in body:
                        return body["data"]
                return body
        except error.HTTPError as exc:
            return self._format_error_response(exc.code, exc.read().decode("utf-8", errors="ignore"))
        except Exception as exc:  # pragma: no cover - network path
            return {"status": "request_error", "error": str(exc)}

    def get_balance(self, ccy: str = "USDT") -> dict[str, Any]:
        data = self._request("GET", "/api/v5/account/balance", params={"ccy": ccy}, signed=True)
        return data[0] if isinstance(data, list) and data else {}

    def get_positions(self, inst_type: str = "SWAP") -> list[dict[str, Any]]:
        data = self._request("GET", "/api/v5/account/positions", params={"instType": inst_type}, signed=True)
        return data if isinstance(data, list) else []

    def get_ticker(self, inst_id: str) -> dict[str, Any]:
        data = self._request("GET", "/api/v5/market/ticker", params={"instId": inst_id}, signed=False)
        return data[0] if isinstance(data, list) and data else {}

    def get_instrument(self, inst_id: str) -> dict[str, Any]:
        data = self._request("GET", "/api/v5/public/instruments", params={"instType": "SWAP", "instId": inst_id}, signed=False)
        return data[0] if isinstance(data, list) and data else {}

    def set_leverage(
        self,
        inst_id: str,
        lever: int | str,
        mgn_mode: str = "isolated",
        pos_side: str = "short",
    ) -> dict[str, Any]:
        payload = {
            "instId": inst_id,
            "lever": str(lever),
            "mgnMode": mgn_mode,
            "posSide": pos_side,
        }
        data = self._request("POST", "/api/v5/account/set-leverage", payload=payload, signed=True)
        return data[0] if isinstance(data, list) and data else {}

    def place_order(
        self,
        symbol: str,
        side: str,
        amount: float,
        price: float,
        leverage: int | None = None,
        pos_side: str = "short",
        reduce_only: bool = False,
    ) -> dict[str, Any]:
        if self.mock_mode:
            mock = {"status": "mocked", "symbol": symbol, "side": side, "amount": amount, "price": price}
            try:
                from notification.serverchan import ServerChanNotifier

                ServerChanNotifier().send(f"模拟下单: symbol={symbol}, side={side}, sz={amount}, price={price}, mock={mock}")
            except Exception:
                pass
            return mock

        payload: dict[str, Any] = {
            "instId": symbol,
            "tdMode": "isolated",
            "side": side,
            "posSide": pos_side,
            "ordType": "market",
            "sz": str(amount),
        }
        if leverage is not None:
            payload["lever"] = str(leverage)
        if reduce_only:
            payload["reduceOnly"] = "true"

        response = self._request("POST", "/api/v5/trade/order", payload)

        # 尝试解析返回以便发送更友好的通知
        try:
            ord_info = None
            if isinstance(response, list) and response:
                ord_info = response[0]
            elif isinstance(response, dict):
                ord_info = response

            ord_id = None
            code = ""
            if isinstance(ord_info, dict):
                ord_id = ord_info.get("ordId") or ord_info.get("clOrdId") or ord_info.get("ord_id")
                code = str(ord_info.get("sCode") or ord_info.get("code") or ord_info.get("status") or "")

            try:
                from notification.serverchan import ServerChanNotifier

                notifier = ServerChanNotifier()
                if code and code not in {"0", "00000"}:
                    notifier.send(f"下单失败: symbol={symbol}, side={side}, sz={amount}, price={price}, response={response}")
                else:
                    notifier.send(f"下单成功: symbol={symbol}, side={side}, sz={amount}, price={price}, ordId={ord_id}, response={response}")
            except Exception:
                pass
        except Exception:
            # 忽略解析/通知错误，不影响返回
            pass

        return response
