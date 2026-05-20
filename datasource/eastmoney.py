from typing import Any, Dict, List


def fetch(symbol: str, date: str) -> Dict[str, Any]:
    return {
        "ok": False,
        "source": "eastmoney_pre_min_disabled",
        "symbol": symbol,
        "date": date,
        "data_granularity": "disabled",
        "error": "disabled_by_policy_use_pytdx_only",
        "raw": None,
    }
