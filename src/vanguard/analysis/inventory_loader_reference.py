"""feature_column_inventory と data_loader SQL の突き合わせ用ヘルパ.

`race_entries` の未修飾列は `_SQL_PREVIOUS_RACES` の target サブクエリを抽出して照合する。
"""

import re
from pathlib import Path

# data_loader.py 内のテーブル別 SQL エイリアス (サブクエリで別名の場合は未検出の余地あり)
TABLE_SQL_ALIASES: dict[str, tuple[str, ...]] = {
    "race_entries": ("re",),
    "race_entry_stats": ("res",),
    "race_entries_extra": ("rex",),
    "race_comments_features": ("rcf",),
    "horses": ("h",),
    "races": ("r",),
    "v_horse_previous_races": ("vhp",),
    "dm_mining_predictions": ("dm",),
    "tm_mining_predictions": ("tm",),
}

# FROM にエイリアスが無く、定数ブロック内の列名のみで参照されるテーブル
TABLE_SQL_CONST_BLOCKS: dict[str, tuple[str, ...]] = {
    "courses": ("_SQL_COURSES",),
    "payouts": (
        "_SQL_PAYOUTS_WIN",
        "_SQL_PAYOUTS_PLACE",
        "_SQL_PAYOUTS_WIDE",
        "_SQL_PAYOUTS_BY_TYPES",
    ),
}


def race_entry_stats_column_referenced_in_loader_sql(column_name: str, *, loader_source: str) -> bool:
    """`race_entry_stats` の物理列名が data_loader 内で `res.<列名>` として参照されるか.

    改行を跨ぐ `res.\\n列名` は `normalize_sql_whitespace` により検出する。

    Args:
        column_name: `information_schema` 相当の列名。
        loader_source: `data_loader.py` のファイル全文。

    Returns:
        `res.{column_name}` が出現すれば True。
    """
    matched, detail = inventory_column_match_in_loader("race_entry_stats", column_name, loader_source=loader_source)
    return matched and detail.startswith("alias:res")


def normalize_sql_whitespace(source: str) -> str:
    """改行・連続空白を 1 スペースに潰し、`alias.<ident>` の検索を安定させる."""
    return re.sub(r"\s+", " ", source)


def load_data_loader_source(repo_root: Path | None = None) -> str:
    """`data_loader.py` の UTF-8 本文を返す."""
    root = repo_root or Path(__file__).resolve().parents[2]
    path = root / "src" / "vanguard" / "analysis" / "data_loader.py"
    return path.read_text(encoding="utf-8")


def _extract_inner_race_entries_subquery_for_target(block: str) -> str | None:
    """_SQL_PREVIOUS_RACES 内の target サブクエリ (FROM race_entries) を抽出する."""
    match = re.search(
        r"JOIN\s*\(\s*(SELECT\s+DISTINCT.+?FROM\s+race_entries.+?)\)\s*target",
        block,
        flags=re.DOTALL | re.IGNORECASE,
    )
    return match.group(1).strip() if match else None


def extract_sql_constant_block(source: str, const_name: str) -> str | None:
    """トップレベル代入 `NAME = \"\"\"...\"\"\"` の本文を取り出す (data_loader の _SQL_* 用)."""
    match = re.search(rf"(?m)^\s*{re.escape(const_name)}\s*=\s*\"\"\"", source)
    if not match:
        return None
    start = match.end()
    end = source.find('"""', start)
    if end == -1:
        return None
    return source[start:end]


def _column_token_in_block(block: str, column_name: str) -> bool:
    if not column_name:
        return False
    return bool(re.search(rf"\b{re.escape(column_name)}\b", block))


def inventory_column_match_in_loader(table_name: str, column_name: str, *, loader_source: str) -> tuple[bool, str]:
    """inventory の 1 行について、data_loader 内で当該物理列が参照されるか.

    Returns:
        (一致したか, 理由ラベル)。不一致時は detail は空文字。
        一致時は ``alias:<alias>`` または ``sql_const:<CONST_NAME>``。
    """
    table = (table_name or "").strip()
    col = (column_name or "").strip()
    if not table or not col:
        return False, ""

    normalized = normalize_sql_whitespace(loader_source)

    aliases = TABLE_SQL_ALIASES.get(table)
    if aliases is not None:
        for alias in aliases:
            needle = f"{alias}.{col}"
            if needle in normalized:
                return True, f"alias:{alias}"

    if table == "race_entries":
        prev_block = extract_sql_constant_block(loader_source, "_SQL_PREVIOUS_RACES")
        if prev_block:
            inner = _extract_inner_race_entries_subquery_for_target(prev_block)
            if inner and _column_token_in_block(inner, col):
                return True, "bare_subquery:_SQL_PREVIOUS_RACES"

    const_names = TABLE_SQL_CONST_BLOCKS.get(table)
    if const_names is not None:
        for const in const_names:
            block = extract_sql_constant_block(loader_source, const)
            if block is not None and _column_token_in_block(block, col):
                return True, f"sql_const:{const}"

    return False, ""


def inventory_column_referenced_in_loader_sql(table_name: str, column_name: str, *, loader_source: str) -> bool:
    """テーブル名・列名が data_loader で参照されるか (エイリアスまたは _SQL_* ブロック)."""
    matched, _ = inventory_column_match_in_loader(table_name, column_name, loader_source=loader_source)
    return matched
