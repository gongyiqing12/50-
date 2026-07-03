from __future__ import annotations

import os
from pathlib import Path
from typing import Any
import urllib.parse
import urllib.request


class ServerChanNotifier:
    """Server酱消息推送封装。"""

    def __init__(self, key: str | None = None) -> None:
        env_path = Path.cwd() / ".env"
        if env_path.exists():
            for raw_line in env_path.read_text(encoding="utf-8").splitlines():
                line = raw_line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                env_key, env_value = line.split("=", 1)
                os.environ.setdefault(env_key.strip(), env_value.strip())

        self.key = key or os.getenv("SERVER_CHAN_KEY", "")
        self.endpoint = "https://sctapi.ftqq.com/"

    def send(self, message: str) -> dict[str, Any]:
        if not self.key:
            return {"success": False, "message": "未配置 Server酱密钥"}

        payload = urllib.parse.urlencode({"title": "OKX AI Trader", "desp": message}).encode("utf-8")
        url = f"{self.endpoint}{self.key}.send"
        last_exc = None
        for attempt in range(3):
            try:
                request = urllib.request.Request(url, data=payload, method="POST")
                with urllib.request.urlopen(request, timeout=10) as response:
                    body = response.read().decode("utf-8", errors="ignore")
                    return {"success": True, "message": message, "response": body}
            except Exception as exc:  # pragma: no cover - network path
                last_exc = exc
        return {"success": False, "message": str(last_exc) if last_exc else "unknown"}
