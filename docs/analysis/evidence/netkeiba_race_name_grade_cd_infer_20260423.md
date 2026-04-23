# `race_name_netkeiba` からの `grade_cd` 補完（2026-04-23）

## 1. 結論

**可能**である。`races.grade_cd` が NULL の行の多くは、`race_name_netkeiba` が **「3歳未勝利」「4歳以上1勝クラス」「2歳新馬」**のようにクラスを明示しており、**単純な部分文字列ルール**で JV の 1 文字 `grade_cd`（`H`/`L`/`G`/`F`/`E`/`D`）に写像できる。

**限界**: **重賞（G1〜G3）**は短い netkeiba 名が **「皐月賞」**のようにクラス記号を含まないことが多く、**名前だけから A/B/C を安定推定できない**（DB上の `grade_cd` が既に入っている行はそのまま尊重する）。

## 2. 実装

| 資産                                                                                                              | 役割                                                                                              |
| ----------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------- |
| [`src/vanguard/analysis/netkeiba_grade_infer.py`](../../../src/vanguard/analysis/netkeiba_grade_infer.py)         | `infer_grade_cd_from_netkeiba_title` / `resolve_grade_cd` / `grade_ja_label_from_resolved_letter` |
| [`tests/unit/test_netkeiba_grade_infer.py`](../../../tests/unit/test_netkeiba_grade_infer.py)                     | 代表文字列の単体テスト                                                                            |
| [`scripts/analyze_intraday_race_card_performance.py`](../../../scripts/analyze_intraday_race_card_performance.py) | `--with-grade-from-db` と併用の **`--fill-grade-from-netkeiba-name`** で結合ラベルを再計算        |

**ルールの優先順**（実装どおり）: `G1`/`G2`/`G3` 明示 → `障害`+`OP` → `新馬` → `未勝利` → `3勝クラス` → `2勝クラス` → `1勝クラス`（または `1勝`+`クラス`）→ `OP`/`公開` → `NN万下`（正規化後の ASCII 桁）→ 失敗時 `None`。

文字列は **NFKC** で正規化し、全角数字の **「３勝クラス」** 等も拾う。

## 3. 実測（c02 `predictions` 同期の `races` 9,543 レース）

`--with-grade-from-db --fill-grade-from-netkeiba-name` 実行時の `grade_block_meta.json` より:

- **`netkeiba_fill_n_races` = 6,971**（= 従来 `grade_cd` が空で `grade_unknown` に落ちていたレース数と一致。補完後は **`grade_unknown` バケットが消える**）。

成果物: `artifacts/analysis/race_card_intraday/20260421-102151_nk_grade_fill/`（`c1_race_half_x_grade_n_races.csv` 等）。

### 3.1 補完後の `race_half` × 級（レース数）の印象

`c1_race_half_x_grade_n_races.csv` より、**前半に未勝利・新馬・1勝クラスが大量に乗る**構成に近づく（従来 NULL が前半に偏っていたのを解消）。

### 3.2 注意

- **本補完は ETL の正本ではない**。恒久運用に載せるなら **バックフィル SQL または取込パイプライン**で `grade_cd` を更新する設計レビューが必要（誤推定時のロールバック・`grade_cd_before` 等）。
- **誤分類リスク**: レア表記・障害・海外風の名寄せはルール外のまま `None`（→ 分析スクリプトでは `grade_unknown`）になる。

## 4. 改訂履歴

| 日付       | 内容                               |
| ---------- | ---------------------------------- |
| 2026-04-23 | 初版（方針・実装位置・実測・注意） |
