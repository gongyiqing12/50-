from __future__ import annotations

from dataclasses import dataclass


@dataclass
class RiskState:
    consecutive_losses: int = 0
    daily_loss: float = 0.0


class RiskManager:
    """管理连续亏损和日内亏损限制。"""

    def __init__(self, max_consecutive_losses: int = 3, daily_loss_limit_pct: float = 0.10) -> None:
        self.max_consecutive_losses = max_consecutive_losses
        self.daily_loss_limit_pct = daily_loss_limit_pct
        self.state = RiskState()

    def record_trade_result(self, pnl: float, balance: float, fee: float) -> None:
        if pnl < 0:
            self.state.consecutive_losses += 1
            self.state.daily_loss += abs(pnl) + fee
        else:
            self.state.consecutive_losses = 0

    def can_trade(self, balance: float) -> bool:
        if self.state.consecutive_losses >= self.max_consecutive_losses:
            return False

        if balance <= 0:
            return False

        daily_limit = balance * self.daily_loss_limit_pct
        return self.state.daily_loss < daily_limit
