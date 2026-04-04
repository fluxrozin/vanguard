"""`race_entries.data_division` の JV データ区分ラベル.

JV-Data 系仕様におけるデータ区分の意味を、監査スクリプトの表示用に正規化する。
実際の DB に格納される値は取り込みパイプラインのマッピングに依存するため、
件数が想定と異なる場合は ETL 定義との突合を正本とする。
"""

from __future__ import annotations

# JV 公式区分(プロジェクト利用者向け仕様の転記。改定時は一次資料と照合すること)。
_JV_LABELS: dict[str, str] = {
    "0": "該当レコード削除(提供ミス等)",
    "1": "出走馬名表(木曜)",
    "2": "出馬表(金/土曜)",
    "3": "速報成績(3着まで確定)",
    "4": "速報成績(5着まで確定)",
    "5": "速報成績(全馬着順確定)",
    "6": "速報成績(全馬着順+コーナ通過順)",
    "7": "成績(月曜)/確定寄りの成績区分",
    "9": "レース中止",
    "A": "地方競馬",
    "B": "海外国際レース",
}


def jv_data_division_label(div: str | None) -> str:
    """データ区分コードを表示用ラベルに変換する."""
    if div is None:
        return "不明(null)"
    raw = str(div).strip()
    if not raw:
        return "不明(空)"
    key = raw.upper() if raw.isalpha() else raw
    if key in _JV_LABELS:
        return _JV_LABELS[key]
    return f"不明({raw})"
