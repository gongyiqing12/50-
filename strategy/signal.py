from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass
class TradeSignal:
    symbol: str
    entry_price: float
    stop_loss: float
    take_profit_1: float
    take_profit_2: float
    leverage: int
    position_size: float
    reason: str


class StrategyEngine:
    """根据 12 小时涨幅榜回撤做空策略生成交易信号。"""

    def __init__(self, threshold_pct: float = 0.32) -> None:
        # 默认涨幅阈值改为 28%
        self.threshold_pct = 0.28

    def analyze_ticker(self, ticker: dict[str, Any], account_balance: float) -> TradeSignal | None:
        symbol = str(ticker.get("symbol", ""))
        high_12h = float(ticker.get("high_12h", 0.0))
        low_12h = float(ticker.get("low_12h", 0.0))
        last_price = float(ticker.get("last", 0.0))

        if high_12h <= 0 or low_12h <= 0:
            return None

        gain = (high_12h - low_12h) / low_12h
        if gain < self.threshold_pct:
            return None

        entry_price = low_12h + (high_12h - low_12h) * 0.84
        # 计算回撤比例（从高点回撤的百分比）并要求在 18%-40% 之间
        retracement = (high_12h - last_price) / (high_12h - low_12h) if (high_12h - low_12h) > 0 else 0.0
        if not (0.18 <= retracement <= 0.40):
            return None
        if last_price > entry_price:
            return None

        stop_loss = high_12h * 1.005
        # 单仓位止盈：15% 与 25%（做空时价格下降为盈利）
        take_profit_1 = entry_price * (1 - 0.15)
        take_profit_2 = entry_price * (1 - 0.25)
        # 最大仓位改为资金账户的 20%，计算为按价格换算的合约张数（近似）
        position_value = account_balance * 0.20
        position_size = position_value / entry_price if entry_price > 0 else 0.0

        return TradeSignal(
            symbol=symbol,
            entry_price=entry_price,
            stop_loss=stop_loss,
            take_profit_1=take_profit_1,
            take_profit_2=take_profit_2,
            leverage=5,
            position_size=position_size,
            reason=f"12h 涨幅 {gain * 100:.2f}% 回撤触发",
        )
