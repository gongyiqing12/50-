from __future__ import annotations

from typing import Any

from strategy.signal import StrategyEngine
from core.risk import RiskManager
from core.okx_client import OKXClient


class TradingBot:
    """模拟盘版 OKX AI Trader。"""

    def __init__(self) -> None:
        self.strategy = StrategyEngine()
        self.risk_manager = RiskManager()
        self.client = OKXClient(flag=0, live_only=True)
        self.running = True

    def _count_open_positions(self) -> int:
        positions = self.client.get_positions("SWAP")
        if not positions:
            return 0
        count = 0
        for p in positions:
            try:
                if float(p.get("pos", 0)) != 0:
                    count += 1
            except Exception:
                continue
        return count

    def _check_and_take_profits(self, ticker: dict[str, Any]) -> None:
        # 遍历持仓，按利润率分批平仓：>=15% 平一半，>=25% 全平
        positions = self.client.get_positions("SWAP")
        if not positions:
            return
        last_price = float(ticker.get("last", 0.0))
        for p in positions:
            try:
                pos_size = float(p.get("pos", 0) or 0)
                if pos_size <= 0:
                    continue
                inst_id = p.get("instId")
                pos_side = p.get("posSide", "")
                # 仅处理做空仓位的止盈（short）
                if pos_side != "short":
                    continue
                entry_price = float(p.get("avgPx") or p.get("bePx") or 0) or 0
                if entry_price <= 0:
                    continue
                profit_pct = (entry_price - last_price) / entry_price
                # 平一半
                if profit_pct >= 0.15 and pos_size > 0.000001:
                    half = pos_size / 2
                    res = self.client.place_order(inst_id, "buy", half, last_price, reduce_only=True)
                    try:
                        from notification.serverchan import ServerChanNotifier

                        ServerChanNotifier().send(f"分批止盈（半平）: inst={inst_id}, qty={half}, result={res}")
                    except Exception:
                        pass
                # 全平
                if profit_pct >= 0.25:
                    res = self.client.place_order(inst_id, "buy", pos_size, last_price, reduce_only=True)
                    try:
                        from notification.serverchan import ServerChanNotifier

                        ServerChanNotifier().send(f"全部止盈: inst={inst_id}, qty={pos_size}, result={res}")
                    except Exception:
                        pass
            except Exception:
                continue

    def run_once(self, ticker: dict[str, Any], account_balance: float) -> dict[str, Any] | None:
        if not self.running:
            return None
        # 首先执行持仓止盈监控
        self._check_and_take_profits(ticker)

        if not self.risk_manager.can_trade(account_balance):
            return None

        # 最多同时开两个仓位
        if self._count_open_positions() >= 2:
            return None

        signal = self.strategy.analyze_ticker(ticker, account_balance)
        if signal is None:
            return None
        # 调整下单量以满足合约最小单位与步长
        inst = self.client.get_instrument(signal.symbol)
        try:
            lot_sz = float(inst.get("lotSz") or inst.get("minSz") or 0.0)
        except Exception:
            lot_sz = 0.0

        qty = signal.position_size
        if lot_sz and qty > 0:
            # 向下取整为 lot_sz 的整数倍
            multiples = int(qty / lot_sz)
            qty = multiples * lot_sz

        if qty <= 0:
            # 无法产生符合最小单位的下单量，发送通知并返回
            try:
                from notification.serverchan import ServerChanNotifier

                ServerChanNotifier().send(f"下单失败：计算出合约下单量为0，symbol={signal.symbol}, requested={signal.position_size}, lotSz={lot_sz}")
            except Exception:
                pass
            return None

        # 使用策略提供的杠杆与仓位
        order_result = self.client.place_order(
            signal.symbol,
            "sell",
            qty,
            signal.entry_price,
            leverage=signal.leverage,
            pos_side="short",
        )
        # 如果下单返回失败，通知
        try:
            if isinstance(order_result, dict):
                code = str(order_result.get("code", ""))
                if code != "0":
                    from notification.serverchan import ServerChanNotifier

                    ServerChanNotifier().send(f"下单失败: {order_result}")
        except Exception:
            pass
        # 下单成功也通知一次
        try:
            if isinstance(order_result, list) or (isinstance(order_result, dict) and str(order_result.get("code", "")) == "0"):
                from notification.serverchan import ServerChanNotifier

                ServerChanNotifier().send(f"下单成功: symbol={signal.symbol}, qty={qty}, leverage={signal.leverage}, result={order_result}")
        except Exception:
            pass
        return {
            "symbol": signal.symbol,
            "entry_price": signal.entry_price,
            "position_size": signal.position_size,
            "leverage": signal.leverage,
            "reason": signal.reason,
            "order_result": order_result,
        }


if __name__ == "__main__":
    bot = TradingBot()
    sample_ticker = {
        "symbol": "BTC-USDT-SWAP",
        "last": 132.0,
        "high_12h": 140.0,
        "low_12h": 100.0,
    }
    result = bot.run_once(sample_ticker, 60.0)
    print(result)
