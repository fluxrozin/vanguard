# Meta 入力に市場由来列を足す前の境界チェックリスト（2026-04-23）

## 0. 目的

[`layer1-decision-layer-spec.md`](../../spec/layer1-decision-layer-spec.md) **§2・§3** に従い、**Meta（第2段）の入力行列**にオッズ・人気・インプライド等を増やす変更の前に、レビューで必ず通す正本とする。本書は **実装承認のゲート**であり、列追加そのものの手順書（`feature-selection-protocol.md`）の代替ではない。

**ラベル（採用）**: 下記 §2 の 6 行を **(A)〜(F)** と表す。**別物**: [`layer1_predictions_db_columns_bundle_outline_20260424.md`](layer1_predictions_db_columns_bundle_outline_20260424.md) **§4 (A)〜(F)** は `predictions` 同梱の**実装タッチポイント**であり、**本書 §2 (A)〜(F)（市場列追加の合議）と対応しない**。`predictions` スキーマ差分の **PR 同時更新**の**列挙雛形**（合議**ではない**手続き用）は同 outline **§5.1**。

## 1. 現状パイプラインの事実（`build_meta_dataset`）

[`build_meta_dataset.py`](../../../src/vanguard/analysis/build_meta_dataset.py) は概ね次の分離を既に行っている。

| 区分               | 主な列・計算                                                                      | オッズの時点                                                                                                                      |
| ------------------ | --------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------- |
| メタ入力の市場代理 | `odds_t30` 由来の `implied_prob`, `confidence_gap`, `base_ev`, 各種 rank / zscore | **発走前スナップ**（`--odds-snapshot`、既定 `t6` 系）                                                                             |
| メタ教師（回収系） | `raw_return` / `target_return` / `is_profitable_bet`                              | `--confirmed-odds-source` 指定時は **`odds_confirmed`** で決済（欠損は `odds_t30` にフォールバック）。未指定時は決済も `odds_t30` |

ログ上の明示: `Split Odds: 特徴量=odds_t30、ターゲット/決済=odds_confirmed`（確定 CSV 結合時）。

**含意**: 新たに「確定オッズだけから作れる列」を **説明変数として** メタ入力に足すのは、§3 の **入力とラベルで同一時刻のオッズを使わない** ルールに直接抵触しやすい。教師側が確定寄りでも、**特徴が未来の歪みを拾う**設計になっていないかを別途検証する。

## 2. チェックリスト（PR / 変更依頼に貼る）

- [ ] **(A) スナップショットキー**を書いたか（例: `t6`）。`build_meta_dataset` の `--odds-snapshot` / `load_odds_snapshot` と **同一語彙**か。
- [ ] **(B) 発走前根拠**: 追加列が **発走前に観測可能**であることの根拠（データ定義・SQL・CSV ヘッダ・時刻列）。
- [ ] **(C) 確定情報のみでないか**: その列が **確定オッズ・確定着順・配当のみ**から計算されていないか。そうなら **Decision 用データセット**（[`decision_dataset.py`](../../../src/vanguard/analysis/decision_dataset.py)）や教師専用パスに寄せる案を検討したか。
- [ ] **(D) Layer1 純粋レーン**との関係: 変更は Layer1 の `layer1_pure` ではなく Meta だが、**Layer1 OOF のレーン名・`run.name`** と混線しないか。メタ入力 CSV の生成コマンド・証跡パスを更新したか。
- [ ] **(E) 再現コマンド**: `feature-selection-protocol.md` §8–10 と `execution-backlog.md` ワークストリーム A（メタ鎖）の **再現コマンド**を記載したか。
- [ ] **(F) p45 採択表**: `p45_step4_adoption_checklist.md` §H（該当あれば）を更新したか。

## 3. 推奨されないパターン（例）

| パターン                                                                                                     | 理由                                                                                          |
| ------------------------------------------------------------------------------------------------------------ | --------------------------------------------------------------------------------------------- |
| 確定オッズからだけ `implied_prob_confirmed` を作り、メタ入力に載せ `target_return`（確定決済）とセットで学習 | 入力と教師が **同一情報源にロックイン**され、表上は分離していても実効リーク・過大評価のリスク |
| `predictions.csv` の `odds` を **無タグ**でメタ特徴に混ぜ、別経路では t6 を使う                              | レビュー不能な **時点の混線**                                                                 |
| Meta の出力をそのまま **本番ポートフォリオ重みの唯一の根拠**にし、Decision レーンを経由しない                | 仕様 §2 の **「市場と対峙する正規の置き場」**との役割衝突                                     |

## 4. 関連ドキュメント・コード

- 主軸仕様: [`layer1-decision-layer-spec.md`](../../spec/layer1-decision-layer-spec.md)
- メタデータセット CLI: `build_meta_dataset.py`（`--confirmed-odds-source`, `--odds-snapshot`）
- Decision v0 行列: [`layer1_decision_data_contract_outline_20260423.md`](layer1_decision_data_contract_outline_20260423.md)
- 特徴・メタ運用: [`feature-selection-protocol.md`](../../spec/feature-selection-protocol.md)（§1・§3.4 D・§7・§11 に本書を接続済み）、[`execution-backlog.md`](../../guide/execution-backlog.md)

## 5. 準備記録（市場列を増やす PR が無いとき）

**2026-04-25**: メタ入力に **新しい市場由来列を追加する変更は行っていない**。合議ゲート（**§2 (A)~(F)**）は **将来の PR 用**として維持し、本日時点ではチェックリストを **レビュー再読のみ**（実装承認の要請なし）。Layer1 側の禁止 JSON と学習列名の静的突合は [`layer1_pure_banned_inventory_alignment_20260425.md`](layer1_pure_banned_inventory_alignment_20260425.md) を正本とする。

## 6. 改訂履歴

| 日付       | 内容                                                                                                           |
| ---------- | -------------------------------------------------------------------------------------------------------------- |
| 2026-04-23 | 初版（現状 Split Odds の要約、チェックリスト、反パターン）                                                     |
| 2026-04-23 | `feature-selection-protocol.md`・`strategy-and-roadmap.md`・`build_meta_dataset.py` ヘッダからの相互参照を追加 |
| 2026-04-25 | §5 準備記録（市場列 PR なし・Layer1 突合正本リンク）、§6 に改訂履歴を繰り下げ                                  |
| 2026-04-25 | §0・§2: **(A)〜(F)** 正本採用。`layer1_predictions...` **§4 (A)〜(F)** との**非対応**を明記                    |
| 2026-04-25 | §0: `layer1_predictions...` **§5.1** へ PR 列挙**雛形**（合議**外**手続き）の参照を追記                        |
