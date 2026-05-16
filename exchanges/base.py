"""
exchanges/base.py — Abstract Exchange interface.

Every exchange implementation must satisfy this contract. Adding a new
venue (Binance, Kraken, Coinbase, etc.) means subclassing Exchange and
implementing four methods. ~100-200 lines per venue.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional


@dataclass
class OrderResult:
    """Returned by place_order. Verified against live position by core/order_guard.py."""
    exchange: str
    symbol: str
    side: str            # "buy" or "sell"
    size: float
    price: Optional[float]
    raw: dict            # full exchange response, kept for debugging


class Exchange(ABC):
    """Abstract base. All exchange wrappers conform to this interface."""

    name: str = "base"

    @abstractmethod
    def place_order(self, symbol: str, side: str, size: float,
                    price: Optional[float] = None) -> OrderResult:
        """Place a market or limit order. Returns OrderResult."""

    @abstractmethod
    def fetch_position(self, symbol: str) -> dict:
        """
        Return the raw position payload from the exchange.
        The normalizer (core/normalizer.py) converts this to internal format.
        """

    @abstractmethod
    def close_position(self, symbol: str) -> dict:
        """Close any open position on this symbol. Returns raw exchange response."""

    @abstractmethod
    def fetch_balance(self) -> float:
        """Return account equity in USD (or USDT-equivalent)."""
