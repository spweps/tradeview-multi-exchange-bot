"""
exchanges/bitget.py — Bitget wrapper.

Notes (see SKILL):
- Uses `holdSide` for direction, `total` for size in raw payloads.
- Futures and spot endpoints differ significantly — this targets USDT-M futures.
"""

from .base import Exchange, OrderResult


class BitgetExchange(Exchange):
    name = "bitget"

    def __init__(self, api_key: str, api_secret: str,
                 passphrase: str, testnet: bool = True):
        import ccxt
        self.client = ccxt.bitget({
            "apiKey": api_key,
            "secret": api_secret,
            "password": passphrase,
            "options": {"defaultType": "swap"},
        })
        if testnet:
            self.client.set_sandbox_mode(True)

    def place_order(self, symbol, side, size, price=None):
        order_type = "limit" if price else "market"
        resp = self.client.create_order(symbol, order_type, side, size, price)
        return OrderResult(self.name, symbol, side, size, price, resp)

    def fetch_position(self, symbol):
        positions = self.client.fetch_positions([symbol])
        return positions[0] if positions else {}

    def close_position(self, symbol):
        pos = self.fetch_position(symbol)
        size = float(pos.get("contracts", 0) or 0)
        if size == 0:
            return {"status": "already_flat"}
        side = "sell" if pos.get("side") == "long" else "buy"
        return self.client.create_order(
            symbol, "market", side, size, params={"reduceOnly": True}
        )

    def fetch_balance(self):
        bal = self.client.fetch_balance()
        return float(bal.get("USDT", {}).get("total", 0))
