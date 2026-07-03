from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any


class SQLiteStore:
    """记录交易与运行日志。"""

    def __init__(self, db_path: str | None = None) -> None:
        self.db_path = Path(db_path or "database/trading.db")
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._connect()

    def _connect(self) -> None:
        self.connection = sqlite3.connect(self.db_path)
        self.connection.execute(
            """
            CREATE TABLE IF NOT EXISTS trades (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                symbol TEXT NOT NULL,
                direction TEXT NOT NULL,
                entry_price REAL NOT NULL,
                exit_price REAL,
                stop_loss REAL,
                take_profit REAL,
                pnl REAL,
                created_at TEXT NOT NULL
            )
            """
        )
        self.connection.commit()

    def add_trade(self, trade: dict[str, Any]) -> None:
        self.connection.execute(
            """
            INSERT INTO trades (symbol, direction, entry_price, exit_price, stop_loss, take_profit, pnl, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                trade["symbol"],
                trade["direction"],
                trade["entry_price"],
                trade.get("exit_price"),
                trade.get("stop_loss"),
                trade.get("take_profit"),
                trade.get("pnl"),
                trade["created_at"],
            ),
        )
        self.connection.commit()

    def list_trades(self) -> list[dict[str, Any]]:
        rows = self.connection.execute(
            "SELECT symbol, direction, entry_price, exit_price, stop_loss, take_profit, pnl, created_at FROM trades"
        ).fetchall()
        return [
            {
                "symbol": row[0],
                "direction": row[1],
                "entry_price": row[2],
                "exit_price": row[3],
                "stop_loss": row[4],
                "take_profit": row[5],
                "pnl": row[6],
                "created_at": row[7],
            }
            for row in rows
        ]
