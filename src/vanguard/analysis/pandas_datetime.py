"""pandas の Timestamp / NaT を型チェッカーと整合させるユーティリティ."""

from __future__ import annotations

from datetime import date, datetime
from typing import cast

import numpy as np
import pandas as pd

# pandas.Timestamp コンストラクタの ts_input に合わせた型 (スタブと呼び出し側を整合させる)
_TimestampCoercible = str | int | float | date | datetime | np.datetime64 | np.integer


def as_normalized_timestamp(value: object) -> pd.Timestamp:
    """日付時刻を pandas Timestamp (時刻は 00:00) に正規化する.

    解釈不能または NaT の入力は ValueError とする。
    """
    ts = value if isinstance(value, pd.Timestamp) else pd.Timestamp(cast(_TimestampCoercible, value))
    if pd.isna(ts):
        msg = f"有効な日付時刻に解釈できない: {value!r}"
        raise ValueError(msg)
    ts_ok = cast(pd.Timestamp, ts)
    normalized = ts_ok.normalize()
    if pd.isna(normalized):
        msg = f"日付の正規化結果が無効: {value!r}"
        raise ValueError(msg)
    return normalized


def as_python_date(value: object) -> date:
    """日付文字列等を datetime.date に変換する。解釈不能・NaT は ValueError。"""
    ts = as_normalized_timestamp(value)
    return ts.date()
