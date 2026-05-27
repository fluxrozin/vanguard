"""レース条件行(クラス・年齢・牝限定等)の表示ラベル組み立て."""

from typing import Any

# JV コード表 2005 (race_type_cd) の短縮表示
RACE_TYPE_SHORT: dict[str, str] = {
    "11": "サラ系2歳",
    "12": "サラ系3歳",
    "13": "サラ系3歳上",
    "14": "サラ系4歳上",
    "18": "サラ障害3歳上",
    "19": "サラ障害4歳上",
    "21": "アラブ系2歳",
    "22": "アラブ系3歳",
    "23": "アラブ系3歳上",
    "24": "アラブ系4歳上",
}

# JV コード表 2007 (eligibility_cd) — ヘッダ表示で使う代表値
ELIGIBILITY_LABELS: dict[str, str] = {
    "001": "100万以下",
    "002": "200万以下",
    "003": "300万以下",
    "005": "1勝クラス",
    "010": "2勝クラス",
    "016": "3勝クラス",
    "099": "9900万以下",
    "100": "1億以下",
    "701": "新馬",
    "702": "未出走",
    "703": "未勝利",
    "999": "オープン",
}

# JV コード表 2006 — よく使う競走記号の一体表記
QUALIFICATION_COMBINED: dict[str, str] = {
    "001": "(指)",
    "003": "[指]",
    "004": "(特指)",
    "020": "牝",
    "021": "牝(指)",
    "023": "牝[指]",
    "024": "牝(特指)",
    "030": "牡・セン",
    "031": "牡・セン(指)",
    "040": "牡・牝",
    "041": "牡・牝(指)",
    "A00": "(混合)",
    "A01": "(混合)(指)",
    "A20": "(混合) 牝",
    "N00": "(国際)",
    "N01": "(国際)(指)",
    "N20": "(国際) 牝",
    "N21": "(国際) 牝(指)",
}

# JV コード表 — 重量種別 (weight_class_cd)
WEIGHT_CLASS_LABELS: dict[str, str] = {
    "1": "ハンデ",
    "2": "別定",
    "3": "馬齢",
    "4": "定量",
}


def _normalize_eligibility_codes(raw: Any | None) -> list[str]:
    if raw is None:
        return []
    if isinstance(raw, list):
        return [str(item).strip() for item in raw]
    return []


def _race_type_short(race_type_cd: str | None) -> str:
    key = (race_type_cd or "").strip()
    if not key or key == "00":
        return ""
    return RACE_TYPE_SHORT.get(key, "")


def _pick_eligibility_label(eligibility_codes: Any | None) -> str:
    for code in _normalize_eligibility_codes(eligibility_codes):
        if not code or code == "000":
            continue
        label = ELIGIBILITY_LABELS.get(code)
        if label:
            return label
    return ""


def _qualification_parts(qualification_cd: str | None) -> list[str]:
    key = (qualification_cd or "").strip().upper()
    if not key or key == "000":
        return []
    combined = QUALIFICATION_COMBINED.get(key)
    if combined:
        return [combined] if combined else []

    parts: list[str] = []
    lead = key[0]
    if lead == "N":
        parts.append("(国際)")
    elif lead == "A":
        parts.append("(混合)")
    elif lead == "M":
        parts.append("九州産馬")
    elif lead == "B":
        parts.append("(父)")
    elif lead == "C":
        parts.append("(市)")
    elif lead == "D":
        parts.append("(抽)")

    mid = key[1] if len(key) > 1 else "0"
    if mid == "2":
        parts.append("牝")
    elif mid == "3":
        parts.append("牡・セン")
    elif mid == "4":
        parts.append("牡・牝")

    tail = key[2] if len(key) > 2 else "0"
    if tail == "1":
        parts.append("(指)")
    elif tail == "3":
        parts.append("[指]")
    elif tail == "4":
        parts.append("(特指)")

    return parts


def _weight_class_label(weight_class_cd: str | None) -> str:
    key = (weight_class_cd or "").strip()
    if not key or key == "0":
        return ""
    return WEIGHT_CLASS_LABELS.get(key, "")


def build_race_condition_line(
    *,
    race_type_cd: str | None,
    qualification_cd: str | None,
    weight_class_cd: str | None,
    eligibility_codes: Any | None,
    eligibility_name: str | None,
) -> str:
    """netkeiba 風の条件行をスペース区切りで組み立てる。例: サラ系3歳 オープン (国際) 牝(指) 馬齢."""
    tokens: list[str] = []

    race_type = _race_type_short(race_type_cd)
    if race_type:
        tokens.append(race_type)

    eligibility = _pick_eligibility_label(eligibility_codes)
    if eligibility:
        tokens.append(eligibility)

    tokens.extend(_qualification_parts(qualification_cd))

    weight_class = _weight_class_label(weight_class_cd)
    if weight_class:
        tokens.append(weight_class)

    if tokens:
        return " ".join(tokens)

    return (eligibility_name or "").strip()
