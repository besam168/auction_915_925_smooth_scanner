from typing import Any, Dict


def fetch(symbol: str, date: str) -> Dict[str, Any]:
    return {
        "ok": False,
        "source": "tencent_tick_disabled",
        "symbol": symbol,
        "date": date,
        "data_granularity": "disabled",
        "error": "disabled_by_policy_use_pytdx_only",
        "raw": None,
    }
