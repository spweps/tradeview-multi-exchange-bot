# tradingview-multi-exchange-bot

A defensive, production-oriented webhook bot that receives TradingView alerts and executes trades across **Bybit**, **Bitget**, and **Hyperliquid**.

Designed for traders who want their Pine Script signals to fire real orders without the bot silently breaking at 3am.

> Built and maintained by [@SPARRYW](https://github.com/sparryw). Available for consulting on extending this to additional exchanges (Binance, Kraken, Coinbase, MEXC, OKX) — typically 2–4 hours per venue. DM on GitHub.

---

## Why this exists

Most TradingView → exchange bots assume an HTTP 200 means the order landed. It doesn't. They cache position state and try to close positions that no longer exist. They re-place orders on every price tick and burn the edge in fees.

This repo demonstrates the defensive patterns that make a webhook bot survive real markets:

- **Position sign normalization** — every exchange reports direction differently; bot logic operates on one internal convention
- **Verified order placement** — never trust a 200; re-fetch and confirm the position actually exists
- **Safe close** — never close based on cached state; always verify live before sending
- **Order throttle** — prevent fee burn from price-tick spam
- **Per-exchange failure isolation** — one venue going down doesn't kill the listener

---

## Architecture

```
TradingView alert (JSON POST)
        │
        ▼
┌──────────────────────┐
│   Flask webhook       │   bot.py
│   - validate secret   │
│   - validate payload  │
│   - route by action   │
└──────────┬───────────┘
           │
           ▼
┌──────────────────────┐
│   core/order_guard    │   place_order_verified, safe_close_position
│   - place + verify    │
│   - normalize         │   ◄── core/normalizer.py
│   - throttle          │   ◄── core/throttle.py
└──────────┬───────────┘
           │
           ▼
┌──────────────────────┐
│   exchanges/*         │   abstract Exchange interface
│   - bybit             │   - bitget
│   - hyperliquid       │   - dryrun (for testing)
└──────────────────────┘
```

---

## Quick start

### 1. Install

```bash
git clone https://github.com/YOUR_GITHUB_USERNAME/tradingview-multi-exchange-bot.git
cd tradingview-multi-exchange-bot
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
```

### 2. Configure

```bash
cp config.example.yaml config.yaml
```

The default config runs in **dry-run mode** — no API keys needed. Webhooks will hit the bot, validate, and simulate fills via the in-memory `DryRunExchange`.

To trade for real, set `dry_run: false` and fill in API credentials for the exchanges you want active.

### 3. Run

```bash
python bot.py
```

Bot listens on `http://0.0.0.0:8080/webhook` by default.

### 4. Send a test webhook

```bash
curl -X POST http://localhost:8080/webhook \
  -H "Content-Type: application/json" \
  -d '{
    "secret": "change_me_to_a_long_random_string",
    "action": "buy",
    "symbol": "BTCUSDT",
    "price": 100000.0,
    "size": 0.01,
    "exchange": "bybit"
  }'
```

Health check:

```bash
curl http://localhost:8080/status
```

---

## TradingView alert template

```json
{
  "secret":   "YOUR_SECRET",
  "action":   "buy",
  "symbol":   "{{ticker}}",
  "price":    {{close}},
  "size":     0.01,
  "exchange": "bybit"
}
```

`action` is one of `buy`, `sell`, or `close`. `exchange` is optional — omit it to broadcast to all enabled venues.

---

## Adding a new exchange

The `Exchange` abstract base class (`exchanges/base.py`) defines four methods:

```python
class Exchange(ABC):
    @abstractmethod
    def place_order(self, symbol, side, size, price=None) -> OrderResult: ...
    @abstractmethod
    def fetch_position(self, symbol) -> dict: ...
    @abstractmethod
    def close_position(self, symbol) -> dict: ...
    @abstractmethod
    def fetch_balance(self) -> float: ...
```

To add a new exchange:

1. Create `exchanges/<name>.py` and subclass `Exchange`
2. Add a sign convention to `core/normalizer.py` (long = +1, short = -1)
3. Register it in `exchanges/__init__.py::build_exchanges()`

That's it. Look at `exchanges/bybit.py` for a ccxt-backed reference, or `exchanges/hyperliquid.py` for a direct-SDK reference.

---

## Tests

```bash
pytest tests/ -v
```

Tests run entirely in dry-run mode against `DryRunExchange` — no API keys, no network.

---

## Security notes

- `config.yaml` is gitignored. Do **not** commit it.
- The webhook secret is required on every payload. Use a long, random string.
- Run behind a reverse proxy (nginx, Caddy) with TLS in production. TradingView's webhook IPs can be allowlisted at the proxy layer.
- API keys: use **trade-only** permissions on every exchange. Never enable withdrawals on a bot's key.

---

## What this repo is and isn't

**It is:** a working reference architecture for receiving TradingView webhooks and executing on multiple exchanges with proper defensive patterns. Production-grade *patterns*, demonstrated with simple example code.

**It is not:** a strategy. No signals, no edge, no PnL. Bring your own Pine Script.

**It is not:** a copy-trading or signal-broadcast service.

---

## License

MIT — see [LICENSE](LICENSE).

---

## Consulting

Open to paid work extending this bot for specific use cases:
- Adding new exchanges (Binance, Kraken, Coinbase, OKX, MEXC, etc.)
- Pine Script strategy porting to webhook-ready alerts
- Custom position management logic (DCA, scaling, hedge mode)
- Backtesting infrastructure

Reach out via GitHub.
