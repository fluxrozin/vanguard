"""構造化コメント ablation 用 TOML テキストの置換 (P4-4 段階 1).

`docs/analysis/evidence/p45_p44_feature_work_plan_20260407.md` §3.3 の列リストと同期すること。
"""

_SC_ONLY_MARKER = 'structured_comment_ablation = "sc_only"'
_CUSTOM_BLOCK_TEMPLATE = 'structured_comment_ablation = "custom"\nstructured_comment_keep_features = {keep_list}'

# 本番 `sc_only` 時の実効 sc_* 列 (features.py の _STRUCTURED_COMMENT_COLS 内 sc_* と一致)
STRUCTURED_COMMENT_SC_ONLY_BASELINE: tuple[str, ...] = (
    "sc_confidence",
    "sc_prev_excuse",
    "sc_prev_excuse_type_ord",
    "sc_improvement",
    "sc_fit_mention_ord",
    "sc_equipment_change",
    "sc_temperament_concern",
    "sc_rest_context_ord",
    "sc_gate_concern",
    "sc_health_concern",
    "sc_body_mention_ord",
)


def format_toml_string_list(names: list[str]) -> str:
    """TOML の文字列配列リテラルを返す."""
    inner = ", ".join(f'"{n}"' for n in names)
    return f"[{inner}]"


def inject_structured_comment_custom_block(base_text: str, keep_features: list[str]) -> str:
    """`structured_comment_ablation = \"sc_only\"` を custom + keep_features に置換する."""
    if base_text.count(_SC_ONLY_MARKER) != 1:
        msg = f"ベース TOML に `{_SC_ONLY_MARKER}` がちょうど 1 回含まれる必要がある"
        raise ValueError(msg)
    block = _CUSTOM_BLOCK_TEMPLATE.format(keep_list=format_toml_string_list(keep_features))
    return base_text.replace(_SC_ONLY_MARKER, block, 1)


def replace_run_section_name(base_text: str, new_name: str) -> str:
    """先頭の `[run]` ブロック内の `name = \"...\"` を置換する."""
    lines = base_text.splitlines(keepends=True)
    in_run = False
    out: list[str] = []
    replaced = False
    for line in lines:
        stripped = line.strip()
        if stripped == "[run]":
            in_run = True
            out.append(line)
            continue
        if stripped.startswith("[") and stripped.endswith("]") and stripped != "[run]":
            in_run = False
        if in_run and stripped.startswith("name = ") and not replaced:
            out.append(f'name = "{new_name}"\n')
            replaced = True
            continue
        out.append(line)
    if not replaced:
        msg = "[run] セクションに name 行が見つからない"
        raise ValueError(msg)
    return "".join(out)
