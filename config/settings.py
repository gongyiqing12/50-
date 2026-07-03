from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


@dataclass
class Settings:
    okx_api_key: str = ""
    okx_secret_key: str = ""
    okx_passphrase: str = ""
    okx_flag: int = 1
    use_mock: bool = True

    @classmethod
    def from_env(cls) -> "Settings":
        env_path = Path.cwd() / ".env"
        if env_path.exists():
            for raw_line in env_path.read_text(encoding="utf-8").splitlines():
                line = raw_line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                key, value = line.split("=", 1)
                os.environ.setdefault(key.strip(), value.strip())

        flag_value = os.getenv("OKX_FLAG", "1")
        api_key = os.getenv("OKX_API_KEY", "")
        return cls(
            okx_api_key=api_key,
            okx_secret_key=os.getenv("OKX_SECRET_KEY", ""),
            okx_passphrase=os.getenv("OKX_PASSPHRASE", ""),
            okx_flag=int(flag_value),
            use_mock=str(flag_value) == "1" or not api_key,
        )
