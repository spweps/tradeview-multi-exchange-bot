"""
exchanges/dryrun.py — Dry-run (paper) exchange for testing without API keys.

Maintains an in-memory position book. Useful for:
- Running the bot out-of-the-box with no credentials
- Integration testing
- Strategy backtests fed live via webhook
"""

from .base import Exchange, OrderResult


class DryRunExchange(Exchange):
    """Simulates fills at the price provided by the webhook."""

    def __init__(self, name: str = "dryrun", starting_balance: float = 10_000.0):
        self.name = name
        self._positions: dict[str, dict] = {}   # symbol -> {"side": str, "size": float, "entry": float}
        self._balance = starting_balance

    def place_order(self, symbol, side, size, price=None):
        fill_price = price if price is not None else 0.0
        existing = self._positions.get(symbol)

        if existing and existing["side"] != side:
            # Flip: close old, open new
            self._positions.pop(symbol)

        self._positions[symbol] = {
            "side": side, "size": size, "entry": fill_price
        }
        return OrderResult(
            self.name, symbol, side, size, fill_price,
            {"status": "filled", "simulated": True}
        )

    def fetch_position(self, symbol):
        p = self._positions.get(symbol)
        if not p:
            return {}
        # Return a payload that the bybit-style normalizer can consume
        return {
            "symbol": symbol,
            "side": "long" if p["side"] == "buy" else "short",
            "contracts": p["size"],
            "entryPrice": p["entry"],
        }

    def close_position(self, symbol):
        if symbol not in self._positions:
            return {"status": "already_flat"}
        self._positions.pop(symbol)
        return {"status": "closed", "simulated": True}

    def fetch_balance(self):
        return self._balance
