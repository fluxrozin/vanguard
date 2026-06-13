"""レース・出馬表関連のドメインモデル."""

import datetime

from pydantic import BaseModel, Field

COURSE_NAMES: dict[str, str] = {
    "01": "札幌",
    "02": "函館",
    "03": "福島",
    "04": "新潟",
    "05": "東京",
    "06": "中山",
    "07": "中京",
    "08": "京都",
    "09": "阪神",
    "10": "小倉",
}

TRACK_TYPES: dict[str, str] = {
    "10": "芝",
    "11": "芝",
    "12": "芝",
    "17": "芝",
    "18": "芝",
    "19": "芝",
    "20": "芝",
    "21": "芝",
    "22": "芝",
    "23": "芝",
    "24": "芝",
    "25": "芝",
    "26": "芝",
    "27": "芝",
    "28": "芝",
    "29": "芝",
    "51": "ダ",
    "52": "ダ",
    "53": "ダ",
    "54": "ダ",
    "55": "ダ",
    "56": "ダ",
    "57": "ダ",
    "58": "ダ",
    "59": "ダ",
}

TRACK_CONDITION_NAMES: dict[str, str] = {
    "0": "--",
    "1": "良",
    "2": "稍重",
    "3": "重",
    "4": "不良",
}

WEATHER_NAMES: dict[str, str] = {
    "1": "晴",
    "2": "曇",
    "3": "雨",
    "4": "小雨",
    "5": "小雪",
    "6": "雪",
}

GRADE_NAMES: dict[str, str] = {
    "A": "G1",
    "B": "G2",
    "C": "G3",
    "D": "重賞",
    "E": "特別",
    "F": "リステッド",
}

SEX_NAMES: dict[str, str] = {
    "1": "牡",
    "2": "牝",
    "3": "セ",
}


class RaceDate(BaseModel):
    """開催日."""

    race_date: datetime.date


class RaceSummary(BaseModel):
    """レース一覧用のサマリー情報."""

    race_id: str
    race_name: str
    race_number: int = Field(description="レース番号 (race_id 末尾 2 桁)")
    course_cd: str = Field(description="競馬場コード")
    course_name: str = Field(description="競馬場名")
    start_time: str = Field(description="発走時刻")
    track_type: str = Field(description="芝/ダ")
    distance: int
    track_condition: str = Field(description="馬場状態")
    weather: str = Field(description="天気")
    grade: str = Field(default="", description="グレード")
    starter_count: int = Field(description="出走頭数")
    data_division: str | None = Field(
        default=None,
        description="代表データ区分 (race_entries から 7,6,5,4,3,2,1,0,9,A,B の先勝ち。一覧の番号バッジ色に使用)",
    )
    result_confirmed: bool = Field(
        default=False,
        description="レース結果確定 (data_division 3-7 / 払戻 / 着順のいずれかで true)",
    )


class RaceEntry(BaseModel):
    """出馬表の 1 行 (1 頭分)."""

    bracket_number: int = Field(description="枠番")
    horse_number: int = Field(description="馬番")
    horse_name: str = Field(description="馬名")
    sex: str = Field(description="性別")
    age: int = Field(description="馬齢")
    jockey_name: str = Field(description="騎手名")
    trainer_name: str = Field(description="調教師名")
    impost_weight: float = Field(description="斤量")
    body_weight: int | None = Field(default=None, description="馬体重 (kg)")
    weight_diff: str = Field(default="", description="馬体重増減")
    odds: float | None = Field(default=None, description="単勝オッズ")
    popularity: int | None = Field(default=None, description="人気順")
    finish_position: int | None = Field(
        default=None,
        description="確定着順 (race_entries.post_final_position。レース未確定・未取得時は null)",
    )


class RaceSnapshotOddsByMinuteResponse(BaseModel):
    """レースの馬番別・分前別単勝オッズスナップショット (odds_anomaly 由来)."""

    race_id: str
    odds_by_horse_and_minute: dict[int, dict[int, float]] = Field(
        default_factory=dict,
        description="馬番 -> 発走 N 分前 -> 単勝オッズ",
    )


class RaceDetail(BaseModel):
    """レース詳細 + 出馬表."""

    race_id: str
    race_name: str
    race_number: int
    race_date: datetime.date
    start_time: str = "--:--"
    round_number: int | None = Field(default=None, description="開催回 (races.round_number)")
    day_number: int | None = Field(default=None, description="開催日目 (races.day_number)")
    course_name: str
    track_type: str
    distance: int
    course_label: str = Field(
        default="",
        description="コース回り・幅の表示用。例 (右 B)、(左)、(直)。未取得時は空文字",
    )
    track_condition: str
    weather: str
    grade: str = ""
    condition_line: str = Field(
        default="",
        description="競走条件の表示行。例 サラ系3歳 オープン (国際) 牝(指) 馬齢。未取得時は空文字",
    )
    eligibility_codes: list[str] = Field(
        default_factory=list,
        description="JV eligibility_cd 配列 (先頭非ゼロが条件表示に使われる)",
    )
    starter_count: int
    data_division: str | None = Field(
        default=None,
        description="代表データ区分 (race_entries から先勝ち。一覧の番号バッジ色に使用)",
    )
    result_confirmed: bool = Field(
        default=False,
        description="レース結果確定 (data_division 3-7 / 払戻 / 着順のいずれかで true)",
    )
    entries: list[RaceEntry]
    db_data_timestamp: datetime.datetime | None = None
    db_data_timestamp_min: datetime.datetime | None = None
    db_data_timestamp_max: datetime.datetime | None = None
    db_timestamp_source: str | None = None
