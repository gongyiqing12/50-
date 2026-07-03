from __future__ import annotations

from flask import Flask, jsonify, render_template_string
from core.okx_client import OKXClient


def create_app() -> Flask:
    app = Flask(__name__)
    client = OKXClient(flag=0, live_only=True)

    @app.get("/")
    def index() -> str:
        return render_template_string(
            """
            <html><body>
            <h1>OKX AI Trader</h1>
            <p>机器人已启动，当前为实盘模式。</p>
            <ul>
                <li><a href="/balance">查看余额</a></li>
                <li><a href="/positions">查看持仓</a></li>
                <li><a href="/status">查看状态</a></li>
            </ul>
            </body></html>
            """
        )

    @app.get("/status")
    def status():
        mode = "live" if not client.mock_mode else "mock"
        return jsonify({"status": "running", "mode": mode})

    @app.get("/balance")
    def balance():
        data = client.get_balance()
        return jsonify({"balance": data})

    @app.get("/positions")
    def positions():
        data = client.get_positions("SWAP")
        return jsonify({"positions": data})

    return app


if __name__ == "__main__":
    app = create_app()
    app.run(host="0.0.0.0", port=5000, debug=False)
