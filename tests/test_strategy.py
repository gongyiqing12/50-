import math

from strategy.signal import StrategyEngine
from core.risk import RiskManager


def test_entry_price_uses_84_percent_retracement_formula():
    engine = StrategyEngine()
    signal = engine.analyze_ticker(
        {
            "symbol": "BTC-USDT-SWAP",
            "last": 132.0,
            "high_12h": 140.0,
            "low_12h": 100.0,
        },
        account_balance=60.0,
    )

    assert signal is not None
    assert math.isclose(signal.entry_price, 133.6, rel_tol=1e-9)
    assert signal.stop_loss == 140.0 * 1.005
    # 更新后的止盈：15% 与 25%
    assert signal.take_profit_1 == signal.entry_price * (1 - 0.15)
    assert signal.take_profit_2 == signal.entry_price * (1 - 0.25)


def test_strategy_filters_out_symbols_below_threshold():
    engine = StrategyEngine()
    signal = engine.analyze_ticker(
        {
            "symbol": "ETH-USDT-SWAP",
            "last": 100.0,
            "high_12h": 120.0,
            "low_12h": 100.0,
        },
        account_balance=60.0,
    )

    assert signal is None


def test_risk_manager_stops_after_three_losses():
    manager = RiskManager(max_consecutive_losses=3, daily_loss_limit_pct=0.10)
    for _ in range(3):
        manager.record_trade_result(-1.0, 60.0, 0.0)

    assert manager.can_trade(60.0) is False


def test_risk_manager_stops_when_daily_loss_limit_reached():
    manager = RiskManager(max_consecutive_losses=3, daily_loss_limit_pct=0.10)
    manager.record_trade_result(-6.0, 60.0, 0.0)

    assert manager.can_trade(60.0) is False
