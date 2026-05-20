from pathlib import Path

from core.filters import apply_filters
from core.metrics import calc_metrics
from core.scoring import calc_smooth_score
from datasource.pytdx_snapshot import fetch_quotes_with_fallback
from datasource.helpers import normalize_symbol, is_sz_mainboard_target
from output.writer import write_outputs
from config import ScanConfig
from models import AuctionData, AuctionTick

BASE_DIR = Path(__file__).resolve().parent.parent
OUTPUT_DIR = BASE_DIR / "outputs"
UNIVERSE_PATH = OUTPUT_DIR / "sz_mainboard_00_universe.json"


def load_universe(cfg: ScanConfig) -> list[str]:
    if cfg.universe_mode == "custom" and cfg.custom_symbols:
        return [normalize_symbol(x) for x in cfg.custom_symbols if is_sz_mainboard_target(x)]

    if UNIVERSE_PATH.exists():
        import json
        obj = json.loads(UNIVERSE_PATH.read_text(encoding="utf-8"))
        selected = obj.get("selected") or []
        return [normalize_symbol(x.get("code", "")) for x in selected if x.get("code")]

    return []


def fetch_with_failover(symbol: str, date_text: str, enabled: bool = True):
    code = normalize_symbol(symbol)
    result = fetch_quotes_with_fallback([code], primary_batch_size=1)
    rows = result.get("rows") or []
    if not rows:
        return {
            "ok": False,
            "source": "pytdx_snapshot",
            "symbol": symbol,
            "date": date_text,
            "data_granularity": "snapshot_polling",
            "error": "pytdx_snapshot_empty",
            "raw": None,
            "stats": result.get("stats") or {},
        }

    row = rows[0]
    bid1 = row.get("bid1")
    ask1 = row.get("ask1")
    last_close = row.get("last_close")
    bid_vol1 = row.get("bid_vol1") or 0
    ask_vol1 = row.get("ask_vol1") or 0

    ref_price = None
    try:
        bid = float(bid1) if bid1 not in (None, "", 0, "0") else None
    except Exception:
        bid = None
    try:
        ask = float(ask1) if ask1 not in (None, "", 0, "0") else None
    except Exception:
        ask = None
    if bid is not None and ask is not None and bid > 0 and ask > 0:
        ref_price = round((bid + ask) / 2, 4)
    elif bid is not None and bid > 0:
        ref_price = round(bid, 4)
    elif ask is not None and ask > 0:
        ref_price = round(ask, 4)

    if ref_price is None:
        return {
            "ok": False,
            "source": "pytdx_snapshot",
            "symbol": symbol,
            "date": date_text,
            "data_granularity": "snapshot_polling",
            "error": "pytdx_no_valid_bid_ask",
            "raw": None,
            "stats": result.get("stats") or {},
        }

    tick = AuctionTick(
        time=str(row.get("servertime") or "09:25:00"),
        price=float(ref_price),
        volume=float(bid_vol1) + float(ask_vol1),
        amount=0.0,
    )
    prev_close = float(last_close or ref_price or 0)
    data = AuctionData(
        symbol=code,
        name=code,
        date=date_text,
        prev_close=prev_close,
        float_mkt_cap=0.0,
        auction_ticks=[tick, tick, tick],
        source="pytdx_snapshot",
        data_granularity="snapshot_polling",
        raw_meta={"stats": result.get("stats") or {}},
    )
    return {"ok": True, "data": data}


def build_row(symbol: str, name: str, date_text: str, source: str, data_granularity: str, metrics, score: float, passed: bool, reasons: list[str]) -> dict:
    return {
        "symbol": symbol,
        "name": name,
        "date": date_text,
        "source": source,
        "data_granularity": data_granularity,
        "tick_count": metrics.tick_count,
        "auction_open_price": metrics.auction_open_price,
        "auction_last_price": metrics.auction_last_price,
        "auction_high": metrics.auction_high,
        "auction_low": metrics.auction_low,
        "range_ratio": metrics.range_ratio,
        "jump_std_ratio": metrics.jump_std_ratio,
        "change_ratio": metrics.change_ratio,
        "rmse_ratio": metrics.rmse_ratio,
        "auction_amt": metrics.auction_amt,
        "amt_float_ratio": metrics.amt_float_ratio,
        "smooth_score": score,
        "passed": passed,
        "fail_reasons": ";".join(reasons),
    }


def run(cfg: ScanConfig):
    symbols = load_universe(cfg)
    all_rows = []

    for symbol in symbols:
        payload = fetch_with_failover(symbol, cfg.date, cfg.runtime.failover_enabled)
        if not payload or not payload.get("ok"):
            all_rows.append({
                "symbol": symbol,
                "name": symbol,
                "date": cfg.date,
                "source": (payload or {}).get("source", "pytdx_snapshot"),
                "data_granularity": (payload or {}).get("data_granularity", "snapshot_polling"),
                "tick_count": 0,
                "auction_open_price": None,
                "auction_last_price": None,
                "auction_high": None,
                "auction_low": None,
                "range_ratio": None,
                "jump_std_ratio": None,
                "change_ratio": None,
                "rmse_ratio": None,
                "auction_amt": None,
                "amt_float_ratio": None,
                "smooth_score": 0.0,
                "passed": False,
                "fail_reasons": (payload or {}).get("error", "pytdx_fetch_failed"),
            })
            continue

        data = payload.get("data")
        metrics = calc_metrics(data)
        passed, reasons = apply_filters(metrics, cfg.thresholds)
        score = calc_smooth_score(metrics, cfg.thresholds, cfg.scoring_weights)
        all_rows.append(build_row(data.symbol, data.name, data.date, data.source, data.data_granularity, metrics, score, passed, reasons))

    passed_rows = [x for x in all_rows if x.get("passed")]
    passed_rows.sort(key=lambda x: x.get("smooth_score", 0), reverse=True)
    passed_rows = passed_rows[: cfg.top_n]
    outputs = write_outputs(BASE_DIR, str(cfg.date).replace("-", ""), passed_rows, all_rows)
    return passed_rows, all_rows, outputs
