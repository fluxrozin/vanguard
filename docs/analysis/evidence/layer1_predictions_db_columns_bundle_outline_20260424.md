# Layer1 `predictions` への DB 発走前列同梱 — 設計メモ（2026-04-24）

## 1. 目的

[`decision_layer_shadow_evaluation_20260424.md`](decision_layer_shadow_evaluation_20260424.md) **§8.6** および [`layer1-decision-layer-spec.md`](../../spec/layer1-decision-layer-spec.md) **§1.1 (b)** に従い、**Decision 層の次のコード着手**は「Layer1 の `predictions` 契約に、発走前に観測可能な **DB 由来列**を同梱できる設計が固まった後」とする。本書は **実装 PR 前の設計境界**を 1 枚に固定する evidence である。仕様の代替ではない。

## 2. 背景（現状ギャップ）

1. **オフライン Stage1**: `profitability_runner` → `predictions.csv` は **`get_feature_columns` 由来の学習列**が中心であり、ローダが触れる列のうち **学習に載せない列**は行に残らないか、別経路のみである。
2. **Decision v0**: `decision_dataset` は `predictions` の既存列＋任意の **発走前オッズスナップショット**（`--join-odds-snapshot`）に依存する（[`layer1_decision_data_contract_outline_20260423.md`](layer1_decision_data_contract_outline_20260423.md) §1）。
3. **Walk-forward 証跡**: Decision の ROI は **現行 7 列**では walk-forward で 1.0 未満（`decision_layer_shadow_evaluation_20260424.md` §8.4）。追加信号は **発走前契約で `predictions` に載る列**から供給するのが §8.6 の前提である。

## 3. 同梱対象の定義（必須ルール）

| ルール                  | 内容                                                                                                                                                                                                                     |
| ----------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| **時刻**                | 対象レースの **発走前**に確定している情報のみ。`post_*`・確定配当・事後指数は **同梱しない**（`feature-selection-protocol.md` §11 と整合）。                                                                             |
| **Layer1 学習との分離** | 同梱列を **Layer1 純粋学習に混ぜるか**は別ゲート。禁止 JSON・`layer1_pure` の挙動を変える場合は [`layer1-decision-layer-spec.md`](../../spec/layer1-decision-layer-spec.md) §4.4 と合議が必要。                          |
| **メタ入力との分離**    | メタ CSV に市場由来列を足す変更は [`meta_market_column_boundary_20260423.md`](meta_market_column_boundary_20260423.md) のチェックリストが正本。`predictions` 同梱と **同一 PR で混線させない**（列の消費者を明示する）。 |
| **キー**                | 既存と同一の **`(race_id, horse_number, race_date)`**（またはリポジトリ正本の馬行キー）で **左結合可能**であること。                                                                                                     |

## 4. 実装タッチポイント（案）

実装順は合議のうえ調整するが、**依存の単方向**を崩さないこと。

1. **列メタデータ**: 同梱列ごとに **ソーステーブル・SQL 断片・観測時刻タグ**（例: `snapshot_phase=t6`）を JSON またはドキュメント 1 枚に記録する（`operations-guide.md` §5.0 のトレース方針と整合）。
2. **`profitability_runner` / `run_walk_forward` の出力**: `predictions.csv` の **スキーマ拡張**（DataFrame 組み立て後の projection、または別 CSV との merge を禁止列チェック後に実行）。**学習特徴に入れない列**を載せる場合は `get_feature_columns` 外だが **`layer1_pure` ガード**に掛かる列は禁止リストと二重確認する。
3. **`build_meta_dataset`**: 入力 `predictions` に余列がある場合の **無視／明示 passthrough／別ファイル**のいずれかを仕様化する（現行の `drop_columns` 運用と衝突しないこと）。
4. **`realtime_features` / API**: `single_race_opt` 経路で **同一列名**が組めるか。無い場合は **パイプライン経路のみ Decision 学習に使う**等のレーン分離を文書化する。
5. **`decision_dataset` / `decision_contract`**: 新列を **DECISION_ROW_SCHEMA** に追加するか、**拡張スキーマ v1.1** としてバージョン管理するかを先に決める。

## 5. 着手前ゲート（チェックリスト）

- [ ] [`meta_market_column_boundary_20260423.md`](meta_market_column_boundary_20260423.md) の該当節を満たす（メタに流す場合）。
- [ ] [`feature-selection-protocol.md`](../../spec/feature-selection-protocol.md) §3.4（本番反映）と **§11**（リーク）に照らし、**比較期間・seed・証跡 1 枚**を先に書く。
- [ ] `layer1-decision-layer-spec.md` §3 のタイムトラベル表に **新列を追記**する（同 PR で仕様を更新）。
- [ ] T3-5 同時更新先（`system-design.md` §5・`api-and-data-contract.md` 等）を PR 説明に列挙する。

## 6. ロールアウト案（参考）

1. **Phase A（オフラインのみ）**: 拡張 `predictions` を **研究 Run ディレクトリ限定**で生成し、`build_decision_dataset` → walk-forward で効果測定。本番 TOML・API は不変。
2. **Phase B（Decision のみ）**: `decision_train` / scorer が拡張列を読む。Layer1 本番 weights は不変。
3. **Phase C（任意）**: メタ入力や Stage1 学習へ載せるかは **別採否**（§5 のゲート）。

## 7. 関連ドキュメント

- [`decision_layer_shadow_evaluation_20260424.md`](decision_layer_shadow_evaluation_20260424.md) §8.6（着手条件）
- [`layer1_decision_data_contract_outline_20260423.md`](layer1_decision_data_contract_outline_20260423.md)
- [`layer1-decision-layer-spec.md`](../../spec/layer1-decision-layer-spec.md) §1.1・§3・§4.4
- [`feature-selection-protocol.md`](../../spec/feature-selection-protocol.md) §3.4・§11
- [`operations-guide.md`](../../guide/operations-guide.md) §5.0（R0〜R5）

## 8. 改訂履歴

| 日付       | 内容                                     |
| ---------- | ---------------------------------------- |
| 2026-04-24 | 初版（C〜E バッチの D 成果物として追加） |
