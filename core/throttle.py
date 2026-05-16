"""
core/throttle.py — Prevent order spam / fee burn.

Bug pattern: price feed updates faster than order placement. Bot cancels
and replaces on every tick. Fees accumulate, edge is destroyed.

Fix: only replace an order if price has moved meaningfully AND enough
time has passed since the last placement.
"""

import time


class OrderThrottle:
    def __init__(self, min_price_delta: float = 0.001, min_delay_ms: int = 500):
        """
        min_price_delta: minimum fractional price move to justify a replace (0.001 = 0.1%)
        min_delay_ms:    minimum time between placements per symbol
        """
        self.min_price_delta = min_price_delta
        self.min_delay_ms = min_delay_ms
        self._last_price: dict[str, float] = {}
        self._last_time: dict[str, float] = {}

    def should_replace(self, symbol: str, new_price: float) -> bool:
        now_ms = time.time() * 1000
        last_price = self._last_price.get(symbol, 0.0)
        last_time = self._last_time.get(symbol, 0.0)

        time_ok = (now_ms - last_time) >= self.min_delay_ms
        if last_price == 0:
            price_ok = True
        else:
            price_ok = abs(new_price - last_price) / last_price >= self.min_price_delta

        return time_ok and price_ok

    def record_placement(self, symbol: str, price: float):
        self._last_price[symbol] = price
        self._last_time[symbol] = time.time() * 1000
