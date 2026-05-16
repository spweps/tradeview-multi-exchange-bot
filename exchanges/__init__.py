"""Exchange wrappers: Bybit, Bitget, Hyperliquid, and DryRun."""

from .base import Exchange, OrderResult
from .dryrun import DryRunExchange

__all__ = ["Exchange", "OrderResult", "DryRunExchange",
           "build_exchanges"]


def build_exchanges(config: dict) -> dict[str, Exchange]:
    """
    Factory: instantiate exchanges based on config flags.

    Dry-run mode short-circuits everything to DryRunExchange instances,
    so the bot runs out of the box with no API keys.
    """
    if config.get("dry_run", True):
        return {
            name: DryRunExchange(name=name)
            for name, ex_cfg in config.get("exchanges", {}).items()
            if ex_cfg.get("enabled", False)
        }

    active: dict[str, Exchange] = {}
    exc_cfg = config.get("exchanges", {})

    if exc_cfg.get("bybit", {}).get("enabled"):
        from .bybit import BybitExchange
        c = exc_cfg["bybit"]
        active["bybit"] = BybitExchange(c["api_key"], c["api_secret"],
                                         testnet=c.get("testnet", True))

    if exc_cfg.get("bitget", {}).get("enabled"):
        from .bitget import BitgetExchange
        c = exc_cfg["bitget"]
        active["bitget"] = BitgetExchange(c["api_key"], c["api_secret"],
                                           c["passphrase"],
                                           testnet=c.get("testnet", True))

    if exc_cfg.get("hyperliquid", {}).get("enabled"):
        from .hyperliquid import HyperliquidExchange
        c = exc_cfg["hyperliquid"]
        active["hyperliquid"] = HyperliquidExchange(
            c["wallet_address"], c["secret_key"],
            testnet=c.get("testnet", True)
        )

    return active
