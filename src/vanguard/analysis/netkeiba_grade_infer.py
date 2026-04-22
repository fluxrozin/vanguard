"""Infer JRA-style races.grade_cd from races.race_name_netkeiba (short netkeiba title).

JVStable `grade_cd` is a single ASCII letter (chk_grade_cd). This module fills
**only** class-like labels where the netkeiba short name is explicit.

**Not inferred** (returns None): G1/G2/G3 proper names without G markers (e.g. 皐月賞),
mixed codes, unknown phrasing. Those should keep NULL or use a curated race list.
"""

from __future__ import annotations

import re
import unicodedata


def normalize_netkeiba_race_title(name: str | None) -> str:
    """NFKC + strip for stable substring checks (fullwidth digits -> ASCII)."""
    if name is None:
        return ""
    s = unicodedata.normalize("NFKC", str(name)).strip()
    return s


def infer_grade_cd_from_netkeiba_title(name: str | None) -> str | None:
    """Return one of A..H,L when the short title clearly encodes class; else None.

    Priority is tuned for strings like ``3歳未勝利``, ``4歳以上1勝クラス``, ``2歳新馬``,
    ``3歳以上障害OP`` (see DB histograms on NULL ``grade_cd`` rows).
    """
    n = normalize_netkeiba_race_title(name)
    if not n:
        return None

    # Explicit G markers (rare in 12-char column but cheap to support)
    if "G1" in n:
        return "A"
    if "G2" in n:
        return "B"
    if "G3" in n:
        return "C"

    # Steeplechase OP before generic OP / 未勝利
    if "障害" in n and "OP" in n:
        return "D"

    # Maiden / unraced (新馬 must beat 未勝利 because 2歳新馬 contains 新馬 only)
    if "新馬" in n:
        return "L"
    if "未勝利" in n:
        return "H"

    # Win-class ladders (longer substrings first)
    if "3勝クラス" in n:
        return "E"
    if "2勝クラス" in n:
        return "F"
    if "1勝クラス" in n or ("1勝" in n and "クラス" in n):
        return "G"

    # Open / labelled OP (flat)
    if "OP" in n or "公開" in n:
        return "D"

    # Allowance-style labels sometimes appear (defensive)
    if re.search(r"[0-9]{2,4}万下", n):
        return "D"

    return None


def db_grade_letter_or_none(raw: object) -> str | None:
    if raw is None:
        return None
    if isinstance(raw, float) and raw != raw:  # NaN
        return None
    s = str(raw).strip()
    if not s or s.lower() == "nan":
        return None
    ch = s.upper()[:1]
    if ch == " ":
        return None
    if ch in {"A", "B", "C", "D", "E", "F", "G", "H", "L"}:
        return ch
    return None


def resolve_grade_cd(grade_cd_db: object, race_name_netkeiba: str | None) -> str | None:
    """Prefer DB ``grade_cd`` when set; otherwise infer from ``race_name_netkeiba``."""
    g = db_grade_letter_or_none(grade_cd_db)
    if g is not None:
        return g
    return infer_grade_cd_from_netkeiba_title(race_name_netkeiba)


# Aligned with scripts/analyze_intraday_race_card_performance._GRADE_CD_TO_LABEL (JA bucket names)
GRADE_LETTER_TO_JA_LABEL: dict[str, str] = {
    "A": "G1",
    "B": "G2",
    "C": "G3",
    "D": "OP",
    "E": "3勝",
    "F": "2勝",
    "G": "1勝",
    "H": "未勝利",
    "L": "新馬",
}


def grade_ja_label_from_resolved_letter(letter: str | None) -> str:
    """Human-readable bucket for analytics (matches existing crosstab labels)."""
    if not letter:
        return "grade_unknown"
    return GRADE_LETTER_TO_JA_LABEL.get(letter, "grade_other_code")
