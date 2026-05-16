"""
core/normalizer.py — Position sign normalization.

Each exchange reports position direction differently. Logic must operate
on a single internal convention; this module is the only translator.

Internal convention:
    +1 = LONG
    -1 = SHORT
     0 = FLAT

Rule: Derive ALL close actions and direction logic from normalized["side"],
NEVER from raw API values.
"""


def normalize_position(raw: dict, exchange: str) -> dict:
    """
    Translate raw exchange position payload to internal format.

    Returns: {"side": 1 | -1 | 0, "size": float, "raw": raw}
    """
    if not raw:
        return {"side": 0, "size": 0.0, "raw": raw}

    if exchange == "bybit":
        side_map = {"long": 1, "short": -1, "Buy": 1, "Sell": -1}
        side = side_map.get(raw.get("side", ""), 0)
        size = float(raw.get("contracts", 0) or raw.get("size", 0) or 0)

    elif exchange == "bitget":
        side_map = {"long": 1, "short": -1}
        side = side_map.get(raw.get("side", "") or raw.get("holdSide", ""), 0)
        size = float(raw.get("contracts", 0) or raw.get("total", 0) or 0)

    elif exchange == "hyperliquid":
        szi = float(raw.get("szi", 0))
        side = 1 if szi > 0 else (-1 if szi < 0 else 0)
        size = abs(szi)

    elif exchange == "dryrun":
        side_map = {"long": 1, "short": -1}
        side = side_map.get(raw.get("side", ""), 0)
        size = float(raw.get("contracts", 0) or 0)

    else:
        raise ValueError(f"Unknown exchange: {exchange}")

    return {"side": side, "size": size, "raw": raw}
