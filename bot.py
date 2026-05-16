"""
bot.py — TradingView webhook receiver for multi-exchange crypto trading.

Architecture:
    TradingView alert (JSON POST)
        ─► Flask webhook handler (this file)
            ─► validate secret + payload
            ─► route by `action`: buy / sell / close
            ─► dispatch to target exchange via verified order placement
                ─► core.order_guard.place_order_verified
                    ─► verify position after fill (no silent failures)

Webhook payload (minimal):
    {
      "secret":   "your_shared_secret",
      "action":   "buy" | "sell" | "close",
      "symbol":   "BTCUSDT",
      "price":    94250.0,
      "size":     0.01,
      "exchange": "bybit" | "bitget" | "hyperliquid"   (optional, default: all)
    }
"""

import logging
import yaml
from flask import Flask, request, jsonify

from exchanges import build_exchanges
from core import (
    place_order_verified, safe_close_position,
    PositionMismatchError, OrderThrottle,
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("bot")

app = Flask(__name__)

config: dict = {}
exchanges: dict = {}
throttle: OrderThrottle | None = None


def load_config(path: str = "config.yaml") -> dict:
    with open(path) as f:
        return yaml.safe_load(f)


def validate_payload(data: dict) -> tuple[bool, str]:
    """Return (ok, error_msg). Reject anything malformed."""
    if data.get("secret") != config.get("webhook", {}).get("secret"):
        return False, "bad secret"
    for field in ("action", "symbol", "price"):
        if field not in data:
            return False, f"missing field: {field}"
    if data["action"] not in ("buy", "sell", "close"):
        return False, f"invalid action: {data['action']}"
    return True, ""


def target_exchanges(data: dict) -> list:
    """If `exchange` is specified, route to that one. Otherwise broadcast."""
    name = data.get("exchange")
    if name:
        ex = exchanges.get(name)
        return [ex] if ex else []
    return list(exchanges.values())


@app.route("/webhook", methods=["POST"])
def webhook():
    data = request.get_json(silent=True) or {}
    ok, err = validate_payload(data)
    if not ok:
        logger.warning(f"Rejected webhook: {err} — payload: {data}")
        return jsonify({"error": err}), 400

    action = data["action"]
    symbol = data["symbol"]
    price  = float(data["price"])
    size   = float(data.get("size", config.get("default_size", 0.01)))

    results: dict = {}
    for ex in target_exchanges(data):
        try:
            if action == "close":
                results[ex.name] = safe_close_position(ex, symbol)
            else:
                # Throttle: skip if we just placed at a nearby price
                if throttle and not throttle.should_replace(f"{ex.name}:{symbol}", price):
                    results[ex.name] = {"status": "throttled"}
                    continue
                results[ex.name] = place_order_verified(
                    ex, symbol, action, size, price=price
                )
                throttle.record_placement(f"{ex.name}:{symbol}", price)

        except PositionMismatchError as e:
            logger.error(f"HALT [{ex.name}]: {e}")
            results[ex.name] = {"error": "position_mismatch", "detail": str(e)}

        except Exception as e:
            # Never let one exchange failure crash the listener
            logger.exception(f"[{ex.name}] unhandled error")
            results[ex.name] = {"error": "exception", "detail": str(e)}

    return jsonify({"action": action, "symbol": symbol, "results": str(results)}), 200


@app.route("/status", methods=["GET"])
def status():
    """Health check + active exchanges."""
    return jsonify({
        "running": True,
        "dry_run": config.get("dry_run", True),
        "exchanges": list(exchanges.keys()),
    }), 200


def main():
    global config, exchanges, throttle
    config = load_config()
    exchanges = build_exchanges(config)
    throttle = OrderThrottle(
        min_price_delta=config.get("throttle", {}).get("min_price_delta", 0.001),
        min_delay_ms=config.get("throttle", {}).get("min_delay_ms", 500),
    )

    logger.info(f"Mode: {'DRY-RUN' if config.get('dry_run') else 'LIVE'}")
    logger.info(f"Active exchanges: {list(exchanges.keys())}")

    host = config.get("server", {}).get("host", "0.0.0.0")
    port = config.get("server", {}).get("port", 8080)
    app.run(host=host, port=port)


if __name__ == "__main__":
    main()
