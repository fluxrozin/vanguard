# Vanguard Doctrine Integration — ロードマップ

本書は [`doctrine-integration-plan.md`](./doctrine-integration-plan.md)（以下「Plan」）の §7 16 週ロードマップを、依存関係・並走関係・Gate 配置を含めて視覚化したものである。日次の手順は [`doctrine-integration-runbook.md`](./doctrine-integration-runbook.md)、Gate 通過判定は [`doctrine-integration-checklist.md`](./doctrine-integration-checklist.md) を参照する。

## 1. 全体像（Gantt 図）

```mermaid
gantt
    title Vanguard Doctrine Integration 16 週ロードマップ
    dateFormat YYYY-MM-DD
    axisFormat W%V
    section P1 ¼ Kelly
    Shadow 評価             :p1a, 2026-06-01, 14d
    ⅛ Kelly 半移行          :p1b, after p1a, 14d
    ¼ Kelly フル移行        :p1c, after p1b, 7d
    section P7 auto-halt
    トリガ実装 (P1 同 PR)   :p7, 2026-06-01, 7d
    section P2 Zone Doctrine
    関数実装 + WFwd        :p2, 2026-06-01, 14d
    section P4 Optuna penalty
    Baseline α=0           :p4a, 2026-06-08, 7d
    Soft α=0.05            :p4b, after p4a, 14d
    Firm α=0.10            :p4c, 2026-07-27, 7d
    Hard α=0.20            :p4d, 2026-08-24, 7d
    section P13 monitoring
    doctrine_alignment      :p13, 2026-06-22, 7d
    section Gate 1
    σ 管理通過判定          :crit, g1, 2026-06-22, 1d
    section P3 signed KL
    関数実装 + Shadow       :p3, 2026-06-29, 14d
    section P6 race_type
    5 分類 + 三段スコープ   :p6, 2026-07-06, 14d
    section P10 敗因
    タクソノミー 6 値       :p10, 2026-07-13, 14d
    section P12 三段トリアージ
    NO_BET 透明化          :p12, 2026-07-20, 7d
    section Gate 2
    Zone × KL 通過判定      :crit, g2, 2026-07-27, 1d
    section P8 暗黙知
    Phase A i・ii          :p8a, 2026-08-03, 7d
    Phase B v・vi・vii     :p8b, after p8a, 7d
    Phase C viii・x        :p8c, after p8b, 7d
    Phase D ix odds_flow   :p8d, after p8c, 3d
    section P9 race-meta
    pace_scenario 学習      :p9, 2026-08-10, 14d
    section P5 Decision 配線
    v0.2 列実装            :p5a, 2026-08-17, 7d
    v0.2 学習              :p5b, after p5a, 7d
    Stage 2 Shadow         :p5c, after p5b, 14d
    Stage 3 本番起動 (合議) :p5d, after p5c, 3d
    section P11 Pre-Off
    DecisionInputContract   :p11, 2026-08-17, 7d
    section Gate 3
    暗黙知+Decision v0.2    :crit, g3, 2026-08-24, 1d
    section P14 PL Portfolio
    抽出 + Shadow          :p14, 2026-09-14, 14d
    section P16 Operator UX
    Stage 0 仕様策定        :p16a, 2026-06-29, 7d
    Stage 1 API 配線        :p16b, after p16a, 14d
    Stage 2 Frontend v0.1   :p16c, after p16b, 14d
    Stage 3 UX 採用判定     :p16d, after p16c, 7d
    Stage 4 本番 UI 固定    :p16e, after p16d, 7d
    section Gate 4
    Decision 本番 + PL      :crit, g4, 2026-09-21, 1d
```

> 上記の `dateFormat` は **W1 = 2026-06-01（月）** を起算日として合議確定した参考値である（W0 キックオフ: [`doctrine_integration_W0_kickoff_20260525.md`](../../docs/analysis/evidence/doctrine_integration_W0_kickoff_20260525.md)）。

## 2. Phase 依存グラフ

```mermaid
graph LR
    P1[P1 ¼ Kelly] --> G1((Gate 1))
    P7[P7 auto-halt] --> G1
    P2[P2 Zone Doctrine] --> G1
    P4A[P4 Baseline] --> P4B[P4 Soft]
    P4B --> G1
    P13[P13 doctrine_alignment] --> G1

    G1 --> P3[P3 signed KL]
    P2 --> P3
    P3 --> P6[P6 race_type]
    P3 --> P10[P10 敗因タクソノミー]
    P6 --> P12[P12 三段トリアージ]
    P12 --> G2((Gate 2))
    P10 --> G2
    P4B --> P4C[P4 Firm]
    P4C --> G2

    G2 --> P8A[P8 暗黙知 A]
    P8A --> P8B[P8 暗黙知 B]
    P8B --> P8C[P8 暗黙知 C]
    P8C --> P8D[P8 odds_flow_signed]
    P3 --> P5A[P5 v0.2 列実装]
    P5A --> P5B[P5 v0.2 学習]
    P11[P11 Pre-Off] --> P5B
    P8D --> P11
    P9[P9 race-meta] --> P5B
    P5B --> G3((Gate 3))
    P8C --> G3
    P11 --> G3

    G3 --> P4D[P4 Hard]
    G3 --> P5C[P5 Stage 2 Shadow]
    P4D --> P5C
    P5C --> P5D[P5 Stage 3 本番起動]
    P5D --> P14[P14 PL Portfolio]
    P14 --> G4((Gate 4))
    P5D --> G4

    P5A --> P16A[P16 Stage 0 仕様]
    P16A --> P16B[P16 Stage 1 API]
    P16B --> P16C[P16 Stage 2 Frontend v0.1]
    P16C --> P16D[P16 Stage 3 採用判定]
    P16D --> P16E[P16 Stage 4 本番固定]
    P16E --> G3

    classDef gate fill:#fee,stroke:#c00,stroke-width:2px;
    class G1,G2,G3,G4 gate;
```

凡例:

- 矩形ノード: Phase（Pn または PnA/B/C/D 段階）
- 円形ノード: Gate（赤枠は通過判定の合議が必要）
- 矢印: 前提依存（着手前に完了させる必要があるもの）

### 2.1 検証タイムライン（Plan §4.7）

| 時期 | 層 | 内容 |
| ---- | -- | ---- |
| **W0〜W1 前** | 層 B | 過去週 replay（3 ストラタ）で装置・Shadow 差分を確認。Gate 待ちを不要にする |
| **W1 木〜** | 層 A 開始 | forward Shadow 週次追跡（P1） |
| **各 Gate 週** | 層 A 正式 | 連続4週 PASS を合議で判定（checklist §3） |

W1 木の「Shadow ラン開始」は forward 週次である。W0 中に層 B（過去週 w06〜w14 等）でリハーサルを完了しておくと、Gate 1 までのリスクを下げられる（runbook §0.8）。

## 3. 週別タスク詳細

各週の主担当タスク、並走タスク、判定ゲートを示す。

### 3.1 W1（最初の 1 週）— 着手

| 日付         | 主タスク                                     | 並走                         | 完了基準                                                       |
| ------------ | -------------------------------------------- | ---------------------------- | -------------------------------------------------------------- |
| W1 月        | P1 Shadow 設定 TOML 作成                     | P2 zone.py 雛形作成          | `budget_profile_5000_180000_shadow_kelly_full.toml` 作成        |
| W1 火        | P7 auto_halt.py 新規実装                     | P2 単体テスト記述            | 4 トリガ定義済み                                                |
| W1 水        | P1 + P7 PR セット作成                        | P2 PR 作成                   | PR 起票・レビュー依頼                                          |
| W1 木        | P1 Shadow ラン開始（forward）                | 層 B 過去週 replay 完了確認  | Shadow run 起動・週次ログ追跡開始                              |
| W1 金        | 進捗共有・調整                               | —                            | Slack/合議で第 1 週レビュー                                    |

### 3.2 W2

| 日付         | 主タスク                                     | 並走                         | 完了基準                                                       |
| ------------ | -------------------------------------------- | ---------------------------- | -------------------------------------------------------------- |
| W2 月        | P1 Shadow 評価第 1 週分集計                  | P4 Baseline 実装             | `_doctrine_penalty` 関数実装                                    |
| W2 火        | P4 Baseline テスト + Optuna run              | P2 portfolio_simulator 統合 | Baseline run 起動                                              |
| W2 水        | P2 zone 列付与の PR merge                    | —                            | `zone` 列が candidate に出る                                   |
| W2 木        | P1 Shadow 評価第 2 週分集計                  | P4 Baseline 結果確認         | Baseline ROI 差分 ±2% 内                                       |
| W2 金        | 週次レポート zone_share 出力                 | —                            | `mvp_weekly/<week>.json` に `zone_share` 出力                  |

### 3.3 W3

| 日付         | 主タスク                                                                 | 並走                         | 完了基準                                            |
| ------------ | ------------------------------------------------------------------------ | ---------------------------- | --------------------------------------------------- |
| W3 月        | P1 Shadow 4 週完了判定 → ⅛ Kelly 移行 PR                                 | P4 Soft α=0.05 Optuna run    | budget_profile が `kelly_fraction=0.125` に更新     |
| W3 火        | 本番 ⅛ Kelly 反映 + auto-halt 動作確認                                   | P4 Soft 結果集計             | 本番反映 + auto-halt 警告ログなし                   |
| W3 水〜金    | 週次運用観察                                                             | P4 Soft Shadow 開始          | 採用ゲート PASS 継続                                |

### 3.4 W4 — Gate 1 判定

| 日付         | 主タスク                                          | 並走                         | 完了基準                                                       |
| ------------ | ------------------------------------------------- | ---------------------------- | -------------------------------------------------------------- |
| W4 月        | P13 doctrine_alignment 週次レポート本番化         | P4 Soft 4 週評価             | 週次 JSON に `doctrine_alignment` 出力                          |
| W4 火        | **Gate 1 判定会議**                               | —                            | Gate 1 通過証跡が evidence に保存                              |
| W4 水        | 通過なら P5 Phase 1.C 準備（フル移行）            | 不通過なら撤退 PR            | —                                                              |
| W4 木〜金    | 通過時: ¼ Kelly フル移行 PR / 不通過時: 撤退対応 | —                            | —                                                              |

### 3.5 W5

| 日付         | 主タスク                                       | 並走                                                | 完了基準                                            |
| ------------ | ---------------------------------------------- | --------------------------------------------------- | --------------------------------------------------- |
| W5 月        | P1 ¼ Kelly フル移行本番反映                    | P3 関数実装開始 / **P16 Stage 0 仕様策定着手**       | `kelly_fraction=0.25` 本番                          |
| W5 火        | P3 zone.py に signed_kl 関数追加               | **P16 webui-guide.md Operator UX 節新設 PR**         | `implied_probability`・`signed_kl` 実装             |
| W5 水        | P3 kl_zone_multiplier 単体テスト              | **P16 理由ラベル文言体系の合議 #14 着手**            | 12 ケース PASS                                      |
| W5 木        | P3 PortfolioParams 拡張                        | —                                                   | `kl_filter_enabled=False` 既定で動作                |
| W5 金        | 週次レビュー                                   | **P16 Stage 0 完了確認**                            | 仕様 PR レビュー通過                                |

### 3.6 W6

| 日付         | 主タスク                                       | 並走                                                  | 完了基準                                            |
| ------------ | ---------------------------------------------- | ----------------------------------------------------- | --------------------------------------------------- |
| W6 月        | P3 portfolio_simulator への注入実装            | P6 classify_race_type 実装 / **P16 Stage 1 API 着手** | `ev_adj *= kl_zone_multiplier(...)` 適用            |
| W6 火        | P3 decision_dataset_v0_2 列定義                | P6 単体テスト / **P16 `no_bet_label` 出力実装**       | `decision_dataset_v0_2_column_order()` 定義          |
| W6 水        | P3 Shadow 開始（`kl_filter_enabled=true`）      | P6 PortfolioParams 拡張 / **P16 OpenAPI 同期確認**    | Shadow run 起動                                     |
| W6 木〜金    | P6 race_type 列付与の PR merge                 | P3 Shadow 評価 / **P16 frontend 型生成**              | `race_type` 列が candidate に出る                   |

### 3.7 W7

| 日付         | 主タスク                                       | 並走                                                  | 完了基準                                            |
| ------------ | ---------------------------------------------- | ----------------------------------------------------- | --------------------------------------------------- |
| W7 月        | P10 loss_reason_taxonomy 関数実装              | P6 race_type filter Shadow / **P16 API 単体テスト**   | 6 値分類関数の単体テスト PASS                       |
| W7 火        | P10 per-horse one-hot 列追加                   | P3 Shadow 第 2 週 / **P16 API PR レビュー**           | 6 + 3 列が Layer1 学習列に追加                      |
| W7 水        | P10 WFwd 評価                                  | P6 SKIP 件数集計 / **P16 Stage 1 完了 / PR merge**    | Brier 改善確認                                      |
| W7 木〜金    | P10 PR merge                                   | P12 週次レポート拡張準備                              | —                                                   |

### 3.8 W8 — Gate 2 判定

| 日付         | 主タスク                                       | 並走                                                | 完了基準                                            |
| ------------ | ---------------------------------------------- | --------------------------------------------------- | --------------------------------------------------- |
| W8 月        | P12 NO_BET 透明化レポート出力                  | P3 Shadow 4 週完了 / **P16 Stage 2 Frontend 着手**   | `no_bet_breakdown` 出力                              |
| W8 火        | **Gate 2 判定会議**                            | **P16 理由ラベル表示コンポーネント実装**            | Gate 2 通過証跡が evidence に保存                   |
| W8 水        | 通過なら P3 signed_kl 本番化 PR               | **P16 shrink フェーズインジケータ実装**             | —                                                   |
| W8 木〜金    | P3 本番反映 / `kl_filter_enabled=true`         | P-H2 configs/backtest 整理 / **P16 v0.1 PR レビュー**| symlink 整備完了                                    |

### 3.9 W9

| 日付         | 主タスク                                       | 並走                                                | 完了基準                                            |
| ------------ | ---------------------------------------------- | --------------------------------------------------- | --------------------------------------------------- |
| W9 月        | P4 Firm α=0.10 Optuna run                      | P8 Phase A 着手 / **P16 v0.1 PR merge**             | Firm run 起動                                       |
| W9 火        | P8 i body_weight_z_3runs Layer1 追加           | P9 race-meta 学習スクリプト / **P16 試用開始**       | SHAP 確認                                           |
| W9 水        | P8 ii jockey_change_direction 追加             | **P16 運用責任者試用 第 1 週**                       | SHAP 確認                                           |
| W9 木        | P4 Firm 結果集計 → 本番採用判定                | —                                                   | `best_portfolio_config.toml` 更新                   |
| W9 金        | 週次レビュー                                   | **P16 試用第 1 週フィードバック収集**               | —                                                   |

### 3.10 W10

| 日付         | 主タスク                                       | 並走                                                  | 完了基準                                            |
| ------------ | ---------------------------------------------- | ----------------------------------------------------- | --------------------------------------------------- |
| W10 月       | P8 v distance_change_signed 追加               | P9 pace_scenario 学習開始 / **P16 試用 第 2 週開始**   | SHAP 確認                                           |
| W10 火       | P8 vi style_consistency 追加                   | **P16 試用フィードバック反映改修**                    | SHAP 確認                                           |
| W10 水       | P8 vii rest_pattern 追加                       | **P16 Stage 3 採用判定レビュー**                       | SHAP 確認                                           |
| W10 木〜金   | Phase B 完了レポート                           | P9 pace_scenario OOF 評価 / **P16 `W10_ux_review.md` 起票** | ablation 証跡完了                                   |

### 3.11 W11

| 日付         | 主タスク                                       | 並走                                                  | 完了基準                                            |
| ------------ | ---------------------------------------------- | ----------------------------------------------------- | --------------------------------------------------- |
| W11 月       | P8 viii prev_time_delta 追加                   | P5 Phase 5.A v0.2 列実装 / **P16 Stage 4 本番固定 PR** | SHAP 確認                                           |
| W11 火       | P8 x form_peak_index 追加                      | P5 v0.2 列書き出し / **P16 `webui-guide.md` を Stable 格上げ** | SHAP 確認                                           |
| W11 水       | P8 ix odds_flow_signed (Decision のみ)         | P11 DecisionInputContract / **P16 完了レポート起票**   | Layer1 禁止列追加                                   |
| W11 木〜金   | P5 v0.2 学習開始                               | P11 列追加完了                                        | Brier 比較                                          |

### 3.12 W12 — Gate 3 判定

| 日付         | 主タスク                                       | 並走                         | 完了基準                                            |
| ------------ | ---------------------------------------------- | ---------------------------- | --------------------------------------------------- |
| W12 月       | P5 v0.2 OOF 評価完了                           | P11 体重 z 追加              | Brier ≤ v0.1                                        |
| W12 火       | **Gate 3 判定会議**                            | —                            | Gate 3 通過証跡が evidence に保存                   |
| W12 水〜金   | 通過なら P5 Stage 2 準備 / 不通過なら撤退      | —                            | —                                                   |

### 3.13 W13

| 日付         | 主タスク                                       | 並走                         | 完了基準                                            |
| ------------ | ---------------------------------------------- | ---------------------------- | --------------------------------------------------- |
| W13 月       | P4 Hard α=0.20 Optuna run                      | P5 Stage 2 Shadow 開始       | Hard run 起動                                       |
| W13 火〜水   | P4 Hard 結果集計 + 合議                        | P5 4 段階閾値スイープ        | 採用 / 撤退 / Firm 維持の三案比較                   |
| W13 木〜金   | P4 結果反映 (Firm or Hard)                     | P5 disagreement 解析         | —                                                   |

### 3.14 W14

| 日付         | 主タスク                                       | 並走                         | 完了基準                                            |
| ------------ | ---------------------------------------------- | ---------------------------- | --------------------------------------------------- |
| W14 月       | P9 race-meta を Decision 層から読む            | P5 Stage 2 評価続行          | DECISION READ 01 / 02 実装                           |
| W14 火〜水   | P9 + P5 連動の Shadow 評価                     | —                            | スコア寄与 evidence                                 |
| W14 木〜金   | P5 disagreement レポート完了                   | —                            | レポート evidence                                   |

### 3.15 W15

| 日付         | 主タスク                                       | 並走                         | 完了基準                                            |
| ------------ | ---------------------------------------------- | ---------------------------- | --------------------------------------------------- |
| W15 月       | **P5 Stage 3 合議**                            | P14 plackett_luce.py 抽出    | 合議 4 条件 PASS / 不通過なら Stage 2 維持           |
| W15 火       | 通過なら本番 `decision_score_threshold > 0`    | P14 PortfolioParams 拡張    | 本番反映                                            |
| W15 水〜金   | 本番運用観察                                   | P14 Shadow 開始              | false negative rate < 5%                            |

### 3.16 W16 — Gate 4 判定

| 日付         | 主タスク                                       | 並走                         | 完了基準                                            |
| ------------ | ---------------------------------------------- | ---------------------------- | --------------------------------------------------- |
| W16 月       | P14 計算時間ベンチマーク                       | —                            | 現行 × 1.3 以内                                     |
| W16 火       | **Gate 4 判定会議 + 四半期合議**               | —                            | Gate 4 通過証跡 + 次四半期計画                      |
| W16 水〜金   | 完走レポート作成 + アーカイブ準備              | —                            | Plan §11.3 のアーカイブ手順実行                     |

## 4. クリティカルパス

依存グラフ上で最も長い経路（中止時は全体が遅れる経路）は次の通りである。

```text
W1: P1 Shadow 開始
W3: P1 ⅛ Kelly
W4: Gate 1
W5: P1 ¼ Kelly + P3 開始
W6: P3 注入
W8: Gate 2
W11: P5 v0.2 列実装
W12: Gate 3
W13: P5 Stage 2 Shadow 開始
W15: P5 Stage 3 合議・本番起動
W16: Gate 4
```

このパスの遅延は全体ロードマップを遅らせる。各週で **このパス上のタスクを最優先**する。並走タスク（P2・P6・P10・P12・P13・**P16**）は遅延しても全体への影響が限定的である。**P16 はバックエンド側のクリティカルパスに含まれない**（Frontend 側で完結）。ただし Stage 1 API 配線の OpenAPI 同期は CI 内で P5 と整合する必要がある。

## 5. 並走可能タスクと独立性

次のタスクは互いに依存しないため、リソースに応じて並走できる。

| 並走グループ                        | タスク                                          | 制約                                                       |
| ----------------------------------- | ----------------------------------------------- | ---------------------------------------------------------- |
| G-A: W1–W4 の基盤グループ           | P1・P7・P2・P4 Baseline・P13                    | 同一 PR セット規律（P1 + P7）以外は独立                    |
| G-B: W5–W8 の Zone × KL 系          | P3・P6・P10・**P16 Stage 0–2**                   | P3 が Shadow 4 週かかるため、P6・P10・P16 を並走で消化     |
| G-C: W9–W11 の暗黙知系              | P8（順次）・P9・**P16 Stage 3–4**                | P8 は **1 特徴量ずつ**追加・SHAP 確認の規律を守る          |
| G-D: W11–W12 の Decision 準備       | P5 Phase 5.A/5.B・P11                           | P11 は P5 Phase 5.A 完了後に v0.2 列を追記                 |
| G-E: W13–W16 の本番化フェーズ       | P4 Hard・P5 Stage 2/3・P9 Decision 連動・P14    | P5 がクリティカルパス、他は並走                            |

## 6. リスケジューリング・遅延対応

### 6.1 各 Gate の遅延許容範囲

| Gate   | 計画週 | 許容遅延 | 遅延時の判断                                       |
| ------ | ------ | -------- | -------------------------------------------------- |
| Gate 1 | W4     | +1 週    | +2 週超なら全体ロードマップを見直し                |
| Gate 2 | W8     | +2 週    | +3 週超なら P3 をスコープ縮小（Decision のみ）     |
| Gate 3 | W12    | +2 週    | +3 週超なら P8 を Phase A・B のみで Gate 3 判定    |
| Gate 4 | W16    | +4 週    | +4 週超なら P14 を保留して Decision のみで完走判定 |

### 6.2 Phase 単位の中止判断

各 Phase の中止判断は Plan §7.3 に従う。

| 状況                                | 対応                                                                              |
| ----------------------------------- | --------------------------------------------------------------------------------- |
| Gate 1 失敗 1 回                    | 当該タスクを research レーンに戻し、ロードマップ続行                              |
| Gate 1 失敗 2 連続                  | 計画全体を見直し、Plan §5 の優先順位を入れ替え                                    |
| Gate 1 未達                         | `staking_mode=fixed` に戻し、auto-halt のみ残す。Optuna penalty α を半減           |
| Gate 2 未達                         | signed KL を Portfolio から外し、Decision のみで読む構成へ後退                    |
| Gate 3 未達                         | 当該特徴量を撤回（Plan §9 思想ロールバック）、Layer1 学習列から除去                |
| Gate 4 未達                         | Decision を Stage 2 に戻し、`decision_score_threshold=0` 復帰                     |
| P16 UI 起因の誤判定（2 週連続）     | Frontend を Stage 2 v0.1 に巻き戻し、バックエンドの `no_bet_label` 出力は維持。`webui-guide.md` を Stable → Draft に降格 |
| 4 ゲート全敗                        | 本ロードマップ全体を中止、Plan §7.4 P-H1〜P-H3 のみ別線で継続                     |

### 6.3 凍結期間（オフシーズン）の取り扱い

JRA 開催が薄い期間（年末年始・夏季休止期間）は、運用指標（ROI / DD / n_bets）の集計サンプルが減るため Gate 判定が不安定になる。本ロードマップでは次の調整を許容する。

- オフシーズン期間中は Gate 判定を保留できる（次の本格開催再開週まで延期）。
- ただし、Phase の **実装作業**（コード・テスト・WFwd）は継続する。
- Shadow 評価期間がオフシーズンを跨ぐ場合、評価期間を 4 週 → 6 週に延長する。

## 7. 役割分担（参考）

| 役割              | 主担当 Phase                                  | 主な責任                                                       |
| ----------------- | --------------------------------------------- | -------------------------------------------------------------- |
| 運用責任者        | P1・P7・P5 Stage 3 合議・P12・P16 Stage 3 試用 | 本番反映の判断、auto-halt 復帰判断、合議の主催、UX 受け入れ試用 |
| モデル責任者      | P2・P3・P6・P8・P9・P10                       | 特徴量・Layer1・race-meta の設計、ablation 証跡                |
| 思想責任者        | Plan §6 棄却項目の守り、§9 ロールバック判断   | Doctrine 全 5 巻の解釈、思想 vs 数値の最終仲裁                 |
| Optuna 担当       | P4                                            | α 段階遷移、best_portfolio_config の管理                       |
| Decision 担当     | P5・P11                                       | Decision 層配線、契約クラス、Stage 2/3 評価                    |
| Frontend 担当     | **P16 Stage 1 API / Stage 2 Frontend / Stage 4 本番固定** | `frontend/` 実装、OpenAPI 同期、shadcn/ui コンポーネント、`webui-guide.md` 同期 |
| インフラ・運用    | 監視ダッシュボード、週次レポート、CI/CD       | P13 ダッシュボード、各 Phase 完了時の同期 PR                   |

3 名以下の小規模チームでは「運用 + モデル」「Decision + Optuna」「思想 + インフラ」のように兼任する。**思想責任者だけは独立確保**（Plan §17.3 三者合議の独立性確保のため）が望ましい。P16 Frontend 担当は Decision 担当と兼任可能であるが、本番 UI の動作確認は別の運用責任者が試用すること（自己レビュー回避）。

## 8. リソース計画

### 8.1 計算リソース

| Phase           | 主な計算リソース要件                                                  |
| --------------- | --------------------------------------------------------------------- |
| P4 Optuna       | trial 500〜2000 × α 段階 4 段階 = 2000〜8000 trial / Optuna study     |
| P5 v0.2 学習    | LightGBM 単体（数分〜数十分）                                         |
| P8 暗黙知       | 各特徴量 WFwd × 9 = LightGBM × 12 ヶ月 × 9 回                         |
| P9 race-meta    | LightGBM × 5 値分類 + 連続値回帰 × 12 ヶ月                             |
| P14 PL Portfolio | MC サンプル 1000〜5000 × レース数 × WFwd 期間                         |

Optuna は本番マシン以外（オフライン）で走らせ、結果 TOML だけ本番反映する。

### 8.2 ストレージ要件

| アーティファクト                         | 期間あたり概算サイズ |
| ---------------------------------------- | -------------------- |
| `artifacts/portfolio_sim_shadow/`        | 1 GB / Phase         |
| `artifacts/wfwd/`                        | 500 MB / Phase       |
| `artifacts/portfolio_opt/`               | 200 MB / Optuna run  |
| `artifacts/monitoring/mvp_weekly/`       | 1 MB / 週            |
| `docs/analysis/evidence/`                | 100 KB / Phase 完了レポート |

合計で 16 週 × 5 GB 程度を見込む。

## 9. 進捗追跡

### 9.1 週次進捗会議

毎週金曜に次を確認する。

- 今週着手した Phase の進捗（runbook の完了チェックリスト充足率）
- 来週の Phase 着手準備（着手前チェックリスト確認）
- クリティカルパス上の遅延有無
- Gate 判定週の場合は Gate 通過条件の確認

### 9.2 月次合議

各 Gate 判定（Gate 1 → 2 → 3 → 4）のタイミングで開催する。合議事項は [`doctrine-integration-checklist.md`](./doctrine-integration-checklist.md) の Gate 章を参照。

### 9.3 四半期合議

ロードマップ完走（W16）または中止判断時に開催する。

- ロードマップ完走判定
- Plan §10 合議事項 12 件の総括
- 次四半期の計画策定
- Plan §11.3 のアーカイブ手順実行

## 10. 完走後のアーカイブ

W16 で Gate 4 通過したら、Plan §11.3 に従い次を実行する。

1. 本書 4 文書（README / plan / runbook / roadmap / checklist）を `docs/history/doctrine-integration-plan-2026q3.md` 等にまとめて移動。
2. `work/materials/` 配下の Doctrine 全 5 巻は `work/materials/` に残す（思想素材集として継続）。
3. `work/plan/` ディレクトリに実行中の他計画書がなければ削除。
4. `docs/history/results-history.md` §6 に完走レポート 1 段落を追記。

中止判断の場合も同様に `docs/history/` に移動し、中止理由・到達点・残課題を明記する。
