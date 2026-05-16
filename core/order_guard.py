"""
core/order_guard.py — Verified order placement and safe position closing.

The two functions here are the defensive heart of the bot:

1. place_order_verified — never trust a 200 response. Always verify
   the position actually exists after placing an order.

2. safe_close_position — never close a position based on cached state.
   Always re-fetch and verify before sending a close.

See SKILL.md "Defensive Module 1" and "Defensive Module 2".
"""

import time
import logging
from .normalizer import normalize_position

logger = logging.getLogger("bot.order_guard")


class PositionMismatchError(Exception):
    """Raised when post-order state doesn't match expectation. HALT, do not retry."""


def place_order_verified(exchange, symbol: str, side: str, size: float,
                         price: float = None, verify_delay: float = 0.5):
    """
    Place an order then verify the position actually landed.

    Raises PositionMismatchError if the exchange returns OK but
    no matching position can be observed afterward.
    """
    order = exchange.place_order(symbol, side, size, price)

    # Brief wait for exchange to process before re-fetch
    time.sleep(verify_delay)

    live = exchange.fetch_position(symbol)
    norm = normalize_position(live, exchange.name)
    expected_side = 1 if side == "buy" else -1

    if norm["side"] == 0:
        raise PositionMismatchError(
            f"[{exchange.name}] Order placed but no position detected — "
            f"order response: {order.raw}"
        )
    if norm["side"] != expected_side:
        raise PositionMismatchError(
            f"[{exchange.name}] Position side mismatch — "
            f"expected {expected_side}, got {norm['side']}"
        )

    logger.info(f"[{exchange.name}] Verified {side} {size} {symbol} @ {price}")
    return {"order": order, "position": norm}


def safe_close_position(exchange, symbol: str, expected_side: int = None):
    """
    Verify the position exists and (optionally) matches expected side
    before attempting to close.

    expected_side: 1 (long), -1 (short), or None to skip the check.
    """
    live = exchange.fetch_position(symbol)
    norm = normalize_position(live, exchange.name)

    if norm["size"] == 0 or norm["side"] == 0:
        logger.info(f"[{exchange.name}] Position already flat on {symbol}, skipping close.")
        return {"status": "already_closed"}

    if expected_side is not None and norm["side"] != expected_side:
        raise PositionMismatchError(
            f"[{exchange.name}] Close aborted on {symbol}: "
            f"expected side {expected_side}, live side {norm['side']}. "
            "Manual review required."
        )

    result = exchange.close_position(symbol)
    logger.info(f"[{exchange.name}] Closed {symbol} (size was {norm['size']})")
    return result
