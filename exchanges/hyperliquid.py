"""
exchanges/hyperliquid.py — Hyperliquid wrapper.

Notes (see SKILL):
- Signed size (positive=long, negative=short) is the cleanest direction signal.
- Lower latency than CEXs but alt-pair depth can be thin.
- API is still maturing — pin SDK versions in requirements.txt.

Uses the official hyperliquid-python-sdk rather than ccxt because ccxt
support is partial as of writing.
"""

from .base import Exchange, OrderResult


class HyperliquidExchange(Exchange):
    name = "hyperliquid"

    def __init__(self, wallet_address: str, secret_key: str, testnet: bool = True):
        from hyperliquid.exchange import Exchange as HlExchange
        from hyperliquid.info import Info
        from hyperliquid.utils import constants
        import eth_account

        base_url = constants.TESTNET_API_URL if testnet else constants.MAINNET_API_URL
        account = eth_account.Account.from_key(secret_key)
        self.wallet = wallet_address
        self.info = Info(base_url, skip_ws=True)
        self.exchange = HlExchange(account, base_url, account_address=wallet_address)

    def place_order(self, symbol, side, size, price=None):
        is_buy = side == "buy"
        # Hyperliquid uses limit orders with IOC for market-equivalent behavior
        order_type = {"limit": {"tif": "Ioc"}} if price is None else {"limit": {"tif": "Gtc"}}
        # Use a wide limit price for market-like execution
        if price is None:
            mids = self.info.all_mids()
            ref = float(mids.get(symbol, 0))
            price = ref * (1.01 if is_buy else 0.99)
        resp = self.exchange.order(symbol, is_buy, size, price, order_type)
        return OrderResult(self.name, symbol, side, size, price, resp)

    def fetch_position(self, symbol):
        state = self.info.user_state(self.wallet)
        for pos in state.get("assetPositions", []):
            p = pos.get("position", {})
            if p.get("coin") == symbol:
                return p
        return {}

    def close_position(self, symbol):
        pos = self.fetch_position(symbol)
        szi = float(pos.get("szi", 0))
        if szi == 0:
            return {"status": "already_flat"}
        is_buy = szi < 0   # opposite side
        size = abs(szi)
        mids = self.info.all_mids()
        ref = float(mids.get(symbol, 0))
        price = ref * (1.01 if is_buy else 0.99)
        return self.exchange.order(
            symbol, is_buy, size, price,
            {"limit": {"tif": "Ioc"}}, reduce_only=True
        )

    def fetch_balance(self):
        state = self.info.user_state(self.wallet)
        return float(state.get("marginSummary", {}).get("accountValue", 0))
