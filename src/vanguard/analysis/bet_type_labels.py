"""券種 (BetType) の表示ラベル."""

from __future__ import annotations

BET_TYPE_LABEL_JA: dict[str, str] = {
    "win": "単勝",
    "show": "複勝",
    "wide": "ワイド",
    "frame_quinella": "枠連",
    "quinella": "馬連",
    "exacta": "馬単",
    "trio": "三連複",
    "trifecta": "三連単",
}


def bet_type_label_ja(bet_type: str) -> str:
    """券種コードを日本語ラベルに変換する."""
    return BET_TYPE_LABEL_JA.get(bet_type, bet_type)
