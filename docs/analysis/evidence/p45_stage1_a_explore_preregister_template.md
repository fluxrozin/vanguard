# P4-5: A ベース設定探索の事前登録（雛形）

`p45_t5_acceptance_criteria.md` §5.2 の精神に従い、**結果を見る前**に試行内容を固定する。本ファイルは **コピーして日付を入れた別名**で使う（例: `p45_stage1_a_explore_preregister_YYYYMMDD.md`）。

**ベースライン A**: `configs/backtest/unified_opt_best_t67_fsd21.toml`（`[model].include_odds=true`・`include_expanded=true`）。

---

## 1. 登録メタ情報

| 項目           | 内容（記入）                                                              |
| -------------- | ------------------------------------------------------------------------- |
| 登録日         | YYYY-MM-DD                                                                |
| 担当・ブランチ | （任意）                                                                  |
| 目的（1 行）   | 例: EV 帯をわずかに上げ、件数をわずかに減らし確定合成を改善するか確認する |

---

## 2. 固定する条件（ベース A と同一にするもの）

| 項目                        | 内容                                                                                                                                |
| --------------------------- | ----------------------------------------------------------------------------------------------------------------------------------- |
| `[period]`                  | `train_start` / `train_end` / `test_start` / `test_end` を **A と同一**（カレンダーを揃える）                                       |
| `[model]` / `[run]`（特徴） | **A と同一**（オッズ・expanded・その他フラグは変えない）                                                                            |
| 確定オッズ突合（T5 比較時） | 比較する run 間で **同一の `--confirmed-odds-csv`** を用いる（窓をずらす場合は `p45_t5_confirmed_odds_window_alignment.md` を参照） |
| 試行の上限                  | 本登録で試す **パターン数の上限**（例: **3 本まで**）。追加は **別紙で事前登録**してから                                            |

---

## 3. 変更する軸（この探索で触るキーのみ列挙）

- 例: `[strategy].ev_thresholds` の下限・上限を A からどうずらすか（具体値）
- 例: `[strategy].min_odds` / `max_odds`（触る場合のみ）
- **触らないこと**: 上記 §2 で固定したキー

（箇条書きで書く）

---

## 4. Run 一覧（事前登録）

| ID  | `[run].name`（一意）                        | 設定ファイルパス                                                  | 変更内容（A からの差分・1 行）                               |
| --- | ------------------------------------------- | ----------------------------------------------------------------- | ------------------------------------------------------------ |
| A0  | `unified_opt_best_t67_fsd21`                | `configs/backtest/unified_opt_best_t67_fsd21.toml`                | 比較用ベース（再実行しない場合は既存成果物パスを §5 に記す） |
| E1  | `unified_opt_best_t67_fsd21_explore_<略称>` | `configs/backtest/unified_opt_best_t67_fsd21_explore_<略称>.toml` | （記入）                                                     |
| E2  | （同上）                                    | （同上）                                                          | （記入）                                                     |

**命名の目安**: `[run].name` は `artifacts/backtest/<name>/<timestamp>/` にそのまま載るため、**英数字とアンダースコア**で短く一意にする。

---

## 5. 実行コマンド（記入）

```bash
# 例（1 本ずつ。DB 要・長時間）
uv run python -m vanguard.analysis.profitability_runner \
  --config configs/backtest/<探索用 TOML> \
  --output-root artifacts/backtest
```

完了後、各 run の **成果物ディレクトリ**（`.../<run.name>/<timestamp>/`）を下表に転記する。

| `[run].name` | 成果物ディレクトリ（`predictions.csv` があるパス） | 実行日時（任意） |
| ------------ | -------------------------------------------------- | ---------------- |
| E1           | `artifacts/backtest/...`                           |                  |

---

## 6. 集約・比較（完了後に記入）

- **確定合成・件数**: `p45_t5_metrics_20260408.md` §3 と同様の指標を算出する。探索 run は `scripts/p45_collect_t5_decision_metrics.py` の **`--extra-stage1-run-names`**（カンマ区切り）で既定 8 本に行を追加し、`--output-stage1-csv` で **別ファイル**に出力するとよい（例: `p45_stage1_a_explore_preregister_20260409.md` §6）。
- **シナリオ固定での感度**を併記する場合: `p45_t5_acceptance_criteria.md` §5.1・§6 を参照。

| 比較項目                               | A0（ベース） | E1  | E2  |
| -------------------------------------- | ------------ | --- | --- |
| `n_bets`（best シナリオ）              |              |     |     |
| `return_multiple_confirmed_div7_synth` |              |     |     |
| メモ                                   |              |     |     |

---

## 7. 解釈メモ・採用に使うか（任意）

（試行後に記入。単一指標のみで確定しないことは `feature-selection-protocol.md` §3.1。）

---

## 8. 改訂履歴

| 日付       | 内容                                                             |
| ---------- | ---------------------------------------------------------------- |
| YYYY-MM-DD | 雛形として `p45_stage1_a_explore_preregister_template.md` を追加 |
