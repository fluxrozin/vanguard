# Vanguard Doctrine Integration — ロードマップ

本書は [`doctrine-integration-plan.md`](./doctrine-integration-plan.md)（以下「Plan」）の §7 ロードマップを、依存関係・並走関係・Gate 配置を含めて視覚化したものである。日次の手順は [`doctrine-integration-runbook.md`](./doctrine-integration-runbook.md)、Gate 通過判定は [`doctrine-integration-checklist.md`](./doctrine-integration-checklist.md) を参照する。

**開発姿勢（2026-06-08）**: **本番運用なし** — 下記 Gantt / Gate は **計画の参照図**。W2 以降の層 A forward は **開発ブロッカーにしない**（[`development-posture.md`](../../docs/guide/development-posture.md)）。

**実績サマリー（2026-06-08）**: 以下 Gantt は **計画の参照図**である。実装は加速トラックで前倒し完了している箇所がある。

| 項目                        | 計画上               | **実績**                                                                                                                     |
| --------------------------- | -------------------- | ---------------------------------------------------------------------------------------------------------------------------- |
| P17 Stage 0a–4              | A10 末（2026-08 頃） | **2026-05-27 リリース済** — [Stage 4 証跡](../../docs/analysis/evidence/doctrine_integration_P17_stage4_release_20260527.md) |
| P17 Stage 5 観察            | リリース後 1 週      | **4b 完走**（2026-06-08）— [w23 monitor](../../docs/analysis/evidence/p17_stage5_w23_monitor_20260608.md)                    |
| 層 B（P3/P8/P14 等）        | W1 以降              | **2026-05-27〜28 完了** — checklist §0.1                                                                                     |
| 戦術 v3 Operator 試用       | —                    | **2026-06-08 本番試用 GO** — AUD-26 観察中                                                                                   |
| マルチユーザー + 自動予測   | —                    | **Phase 5 GO** · AUD-5 クローズ（2026-06-08）                                                                                |
| C#25 BetTypeSpec            | —                    | **Prod GO**（2026-06-02）· **C25-GO-2 forward 完走**（2026-06-08）                                                             |
| OTP C/D3                    | —                    | **2026-06-01 本番配線（開発ホスト）** — E は No-Go                                                                           |
| Gate 1 正式（層 A forward） | W4                   | **W1=2026w23 完走**（2026-06-08）· **W2=2026w24 DB 待ち** · Gate 1–3 **1/2 週**                                             |

**進行中の真実の源**: [`doctrine-integration-checklist.md`](./doctrine-integration-checklist.md) · 直近キュー [`execution-backlog.md`](../../docs/guide/execution-backlog.md)

**トラック**: **加速 10 週（A1–A10）** を既定とする（Plan §4.7.6 / §7.5）。§1・§3A が加速の正本。§1.2・§3 は **標準 16 週**の参照用として残す。

## 1. 全体像（Gantt 図）

### 1.1 加速トラック（10 週・既定）

```mermaid
gantt
    title Doctrine Integration — 加速 10 週（層 B 日次 + 層 A 2週/Gate）
    dateFormat YYYY-MM-DD
    axisFormat A%V
    section 層 B 実装
    P3+P6+P10 実装・9週バッチ    :a1impl, 2026-06-01, 5d
    P3 Shadow B + P8 Phase A      :a3b, after a1impl, 5d
    P5 v0.2 + P9 + P11            :a7impl, 2026-06-22, 7d
    section P17 Web UI 新設計（Frontend 専属）
    Stage 0a–4 完了済（2026-05-27） :done, p17done, 2026-05-12, 15d
    Stage 5 観察（継続中）         :active, p17f, 2026-05-27, 14d
    section Stage 3b ビジュアルリフレッシュ（A8〜A10 圧縮）
    PR ① トークン               :p17vr1, 2026-07-20, 3d
    PR ② 共通コンポーネント       :p17vr2, after p17vr1, 4d
    PR ③ PRO 画面群              :p17vr3, after p17vr2, 4d
    PR ④ PLAY 画面群             :p17vr4, after p17vr3, 4d
    section 層 A forward
    Gate1 forward 2週            :a1f, 2026-06-01, 14d
    Gate2 forward 2週            :a5f, 2026-06-29, 14d
    Gate3 forward 2週            :a8f, 2026-07-20, 14d
    Gate4 forward 4週 P5+P17 obs :a9f, 2026-08-03, 28d
    section Gate
    Gate 1                       :crit, g1a, 2026-06-15, 1d
    Gate 2                       :crit, g2a, 2026-07-13, 1d
    Gate 3                       :crit, g3a, 2026-08-03, 1d
    Gate 4                       :crit, g4a, 2026-09-07, 1d
```

> P17（Web UI 全面新設計）: **Stage 0a–4 は 2026-05-27 完了済**（実績バナー参照）。上記 Gantt の P17 節は **Stage 5 観察のみ継続**を示す。Stage 3b ビジュアルリフレッシュは Stage 3 試用 PASS 後に実施済み。Gate 4 通過判定の前提に「P17 リリース完了 + 新統計 forward 観察体制確立」を含める（Plan §5.17 / §10 #18）。
>
> 起算 **A1 = 2026-06-01** は W1 と同一。層 B バッチは **営業日 1〜2 日**で w06〜w14 を消化する前提（runbook §0.9）。
>
> **Stage 3b ビジュアルリフレッシュ（2026-05-26 追記）**: Stage 3 試用 PASS（A7 末・完了済）を受け、Stage 3b として `/v2/*` 全画面のビジュアルリフレッシュ（PRO=`#1e3a8a` 白文字運用 / PLAY=`#f97316` 黒文字運用必須・モバイル edge-to-edge 原則）を **A8〜A10 に圧縮**して実施する（4 PR・約 15 日）。Stage 4 リリース（A10 末）の**直前に Stage 3b 完了**を配置することで、Gate 4 通過判定（P17 リリース完了 + 新統計 forward 観察体制確立）の前提を満たす。圧縮依存パス: Stage 3 PASS → Stage 3b（PR ①〜④）→ Stage 4 リリース → Stage 5 観察。要件書 v1.0: [`doctrine_integration_P17_stage3b_visual_refresh_requirements_20260526.md`](../../docs/analysis/evidence/doctrine_integration_P17_stage3b_visual_refresh_requirements_20260526.md) §13.1。

### 1.2 標準トラック（16 週・参照）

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
    section P16 Operator UX（縮小）
    Stage 0 仕様策定（既完了）  :p16a, 2026-06-29, 7d
    Stage 1 API 配線（既完了）  :p16b, after p16a, 14d
    section P17 Web UI 全面新設計
    Stage 0a 画面棚卸し         :p17a, 2026-06-01, 14d
    Stage 0b 設計凍結           :p17b, after p17a, 14d
    Stage 1 BE 配線             :p17c, after p17b, 28d
    Stage 2 Frontend 実装       :p17d, after p17c, 35d
    Stage 3 試用                :p17e, after p17d, 7d
    Stage 4 リリース            :p17f, after p17e, 7d
    Stage 5 観察                :p17g, after p17f, 7d
    section Gate 4
    Decision 本番 + PL + P17    :crit, g4, 2026-09-21, 1d
```

> P17（Web UI 全面新設計）は v2.3 で W1–W16 全期間を担当する Frontend 専属クリティカルパス。Gate 4 通過判定の前提に「P17 リリース完了 + 新統計 forward 観察体制確立」を含める（Plan §5.17 / §10 #18）。**P16 は Stage 0–1 までで完了**（Stage 2–4 と影響プレビュー UI は P17 に統合済み）。
>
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

    P5A --> P16A[P16 Stage 0 仕様<br/>既完了]
    P16A --> P16B[P16 Stage 1 API<br/>既完了]
    P16B --> P17A[P17 Stage 0a 画面棚卸し]

    P17A --> P17B[P17 Stage 0b 設計凍結<br/>三者合議]
    P17B --> P17C[P17 Stage 1 BE 配線<br/>session_mode + preview API]
    P17C --> P17D[P17 Stage 2 Frontend 実装<br/>PRO/PLAY/設定/監視 全画面]
    P17D --> P17E[P17 Stage 3 試用]
    P17E --> P17F[P17 Stage 4 リリース<br/>single_race_opt 廃止]
    P17F --> P17G[P17 Stage 5 観察]
    P17G --> G4

    classDef gate fill:#fee,stroke:#c00,stroke-width:2px;
    classDef done fill:#efe,stroke:#080,stroke-width:1px;
    class G1,G2,G3,G4 gate;
    class P16A,P16B done;
```

凡例:

- 矩形ノード: Phase（Pn または PnA/B/C/D 段階）
- 円形ノード: Gate（赤枠は通過判定の合議が必要）
- 矢印: 前提依存（着手前に完了させる必要があるもの）

### 2.1 検証タイムライン（Plan §4.7 / §4.7.6）

| トラック | 開発（層 B）                                                        | 本番（層 A）                                                       |
| -------- | ------------------------------------------------------------------- | ------------------------------------------------------------------ |
| **加速** | **日次**: 9週バッチ・Merge GO。Gate 前 3 ストラタは W0 同様 1〜2 日 | **2 週/Gate**（P5 Stage 3 のみ 4 週）。Gate 会議は B 証跡 + A 2 週 |
| **標準** | W0〜W1 前に 3 ストラタ完了                                          | 各 Gate で **連続4週** forward                                     |

加速時も **層 B の PASS は層 A の代替にならない**（Plan §4.7.1）。ただし **実装着手は層 A 待ちにしない**。

## 3A. 加速週別タスク（A1–A10）

| 週      | 層 B（1〜3 営業日で回す）                                                                                              | 層 A（カレンダー）                        | Gate / 本番                                                          |
| ------- | ---------------------------------------------------------------------------------------------------------------------- | ----------------------------------------- | -------------------------------------------------------------------- |
| **A1**  | `run-weekly-shadow-batch` 全週 + P3 実装 merge / P6・P10 着手 / **P17 Stage 0a 画面棚卸し（Frontend 専属）**           | `run_doctrine_layer_a_weekly.sh` 週1      | —                                                                    |
| **A2**  | P6・P12・P10 merge / P4 Firm オフライン / **P17 Stage 0b 設計凍結（三者合議）**                                        | 週2 + B 中期 w10–w13 で P1 Shadow 4週判定 | **⅛ Kelly** Prod GO                                                  |
| **A3**  | P3 `kl_filter` Shadow B / P8 i・ii / **P17 Stage 1 BE 配線着手（`session_mode` 導入）**                                | —                                         | —                                                                    |
| **A4**  | P8 v–vii / P9 学習 / P5 v0.2 列 / **P17 Stage 1 影響プレビュー API・統計分離フィルタ**                                 | —                                         | —                                                                    |
| **A5**  | Gate 1 evidence 整理 / **P17 Stage 1 完了・Stage 2 着手（PRO ダッシュボード）**                                        | forward 週1–2 集計                        | **▸ Gate 1** → ¼ Kelly                                               |
| **A6**  | P3・P6 Prod GO 準備 / **P17 Stage 2 PRO 1 レース画面**                                                                 | G2 forward 週1                            | —                                                                    |
| **A7**  | P10 WF / P12 レポート / **P17 Stage 2 PLAY 全画面**                                                                    | G2 forward 週2                            | —                                                                    |
| **A8**  | P8 C/D / P11 / P5 学習 / **P17 Stage 2 設定・監視画面** / **P17 Stage 3b PR ① トークン + PR ② 共通コンポーネント着手** | G3 forward 週1                            | **▸ Gate 2**                                                         |
| **A9**  | P4 Hard / P5 Stage 2 Shadow B / **P17 Stage 3 試用 1 週** / **P17 Stage 3b PR ② 完 + PR ③ PRO 画面群**                 | G3 週2 + G4 週1                           | **▸ Gate 3**                                                         |
| **A10** | P14 / P5 disagreement / **P17 Stage 3b PR ④ PLAY 画面群 → Stage 4 リリース + Stage 5 観察 1 週**                       | G4 forward **4週**                        | **▸ Gate 4**（P17 リリース完了 + 新統計 forward 観察体制確立を含む） |

**A1 の初日バッチ例**（runbook §0.9）:

```bash
uv run task analysis:run-weekly-shadow-batch -- \
  --iso-year 2026 --week-from 6 --week-to 14 \
  --run-config-path configs/portfolio/budget_profile_5000_180000.toml \
  --shadow-config-path configs/portfolio/budget_profile_5000_180000_shadow_kelly_full.toml \
  --comparison-output-dir "artifacts/monitoring/mvp_weekly/shadow_comparison/runs/doctrine_accel_a1_<yyyymmdd>"
```

## 3. 週別タスク詳細（標準・16 週）

各週の主担当タスク、並走タスク、判定ゲートを示す。

### 3.1 W1（最初の 1 週）— 着手

| 日付  | 主タスク                      | 並走（Frontend 専属: **P17 Stage 0a 画面棚卸し**）             | 完了基準                                                                           |
| ----- | ----------------------------- | -------------------------------------------------------------- | ---------------------------------------------------------------------------------- |
| W1 月 | P1 Shadow 設定 TOML 作成      | P2 zone.py 雛形作成 / **P17: 既存 UI 全画面の機能列挙開始**    | `budget_profile_5000_180000_shadow_kelly_full.toml` 作成 / 既存 UI 機能リスト v0.1 |
| W1 火 | P7 auto_halt.py 新規実装      | P2 単体テスト記述 / **P17: 新設計の画面一覧 v0.1**             | 4 トリガ定義済み / 画面一覧ドラフト                                                |
| W1 水 | P1 + P7 PR セット作成         | P2 PR 作成 / **P17: 遷移図 v0.1**                              | PR 起票・レビュー依頼 / 遷移図ドラフト                                             |
| W1 木 | P1 Shadow ラン開始（forward） | 層 B 過去週 replay 完了確認 / **P17: コンポーネント階層 v0.1** | Shadow run 起動・週次ログ追跡開始 / コンポーネント階層 v0.1                        |
| W1 金 | 進捗共有・調整                | **P17: 画面棚卸し PR レビュー依頼**                            | Slack/合議で第 1 週レビュー / 棚卸し PR 起票                                       |

### 3.2 W2

| 日付  | 主タスク                        | 並走（Frontend 専属: **P17 Stage 0a 画面棚卸し完了**）          | 完了基準                                                      |
| ----- | ------------------------------- | --------------------------------------------------------------- | ------------------------------------------------------------- |
| W2 月 | P1 Shadow 評価第 1 週分集計     | P4 Baseline 実装 / **P17: 画面棚卸し PR レビュー反映**          | `_doctrine_penalty` 関数実装                                  |
| W2 火 | P4 Baseline テスト + Optuna run | P2 portfolio_simulator 統合 / **P17: 状態管理戦略案**           | Baseline run 起動 / 状態管理 ADR ドラフト                     |
| W2 水 | P2 zone 列付与の PR merge       | **P17: 画面棚卸し PR merge / `webui-guide.md` v3.0 Draft 起票** | `zone` 列が candidate に出る                                  |
| W2 木 | P1 Shadow 評価第 2 週分集計     | P4 Baseline 結果確認 / **P17: PR レビュー対応**                 | Baseline ROI 差分 ±2% 内                                      |
| W2 金 | 週次レポート zone_share 出力    | **P17: Stage 0a 完了確認・Stage 0b 設計凍結着手予告**           | `mvp_weekly/<week>.json` に `zone_share` 出力 / Stage 0a 完了 |

### 3.3 W3

| 日付      | 主タスク                                 | 並走（Frontend 専属: **P17 Stage 0b 設計凍結**）                | 完了基準                                        |
| --------- | ---------------------------------------- | --------------------------------------------------------------- | ----------------------------------------------- |
| W3 月     | P1 Shadow 4 週完了判定 → ⅛ Kelly 移行 PR | P4 Soft α=0.05 Optuna run / **P17: PRO/PLAY フロー仕様化**      | budget_profile が `kelly_fraction=0.125` に更新 |
| W3 火     | 本番 ⅛ Kelly 反映 + auto-halt 動作確認   | P4 Soft 結果集計 / **P17: 影響プレビュー UX 仕様化**            | 本番反映 + auto-halt 警告ログなし               |
| W3 水〜金 | 週次運用観察                             | P4 Soft Shadow 開始 / **P17: 理由ラベル UI・shrink 表示仕様化** | 採用ゲート PASS 継続                            |

### 3.4 W4 — Gate 1 判定 / P17 Stage 0b 完了

| 日付      | 主タスク                                         | 並走（Frontend 専属: **P17 Stage 0b 設計凍結 PR**）                         | 完了基準                                             |
| --------- | ------------------------------------------------ | --------------------------------------------------------------------------- | ---------------------------------------------------- |
| W4 月     | P13 doctrine_alignment 週次レポート本番化        | P4 Soft 4 週評価 / **P17: `single_race_opt` 廃止方針 PR 起票**              | 週次 JSON に `doctrine_alignment` 出力 / 廃止方針 PR |
| W4 火     | **Gate 1 判定会議**                              | **P17: 統計連続性方針（新統計起点リセット）合議**                           | Gate 1 通過証跡が evidence に保存                    |
| W4 水     | 通過なら P5 Phase 1.C 準備（フル移行）           | **P17: Stage 0b 凍結 PR レビュー（三者合議: 運用・モデル・思想）**          | —                                                    |
| W4 木〜金 | 通過時: ¼ Kelly フル移行 PR / 不通過時: 撤退対応 | **P17: 凍結 PR merge・`webui-guide.md` v3.0 Draft 確定 / Stage 1 着手予告** | —                                                    |

### 3.5 W5 — P17 Stage 1 着手

| 日付  | 主タスク                         | 並走（Frontend 専属: **P17 Stage 1 バックエンド配線**）              | 完了基準                                |
| ----- | -------------------------------- | -------------------------------------------------------------------- | --------------------------------------- |
| W5 月 | P1 ¼ Kelly フル移行本番反映      | P3 関数実装開始 / **P17: `session_mode` フィールド導入 PR**          | `kelly_fraction=0.25` 本番              |
| W5 火 | P3 zone.py に signed_kl 関数追加 | **P17: `var/play_mode/<session_id>/` ストレージ設計**                | `implied_probability`・`signed_kl` 実装 |
| W5 水 | P3 kl_zone_multiplier 単体テスト | **P17: 統計分離フィルタ実装（`mvp_weekly` / `bankroll_log.jsonl`）** | 12 ケース PASS                          |
| W5 木 | P3 PortfolioParams 拡張          | **P17: PLAY mode 予算変換ロジック実装（残額 × 30% 上限）**           | `kl_filter_enabled=False` 既定で動作    |
| W5 金 | 週次レビュー                     | **P17: 単体テスト `test_play_session_isolation.py` 雛形**            | 仕様 PR レビュー通過                    |

### 3.6 W6

| 日付      | 主タスク                                   | 並走（Frontend 専属: **P17 Stage 1 影響プレビュー API**）                         | 完了基準                                    |
| --------- | ------------------------------------------ | --------------------------------------------------------------------------------- | ------------------------------------------- |
| W6 月     | P3 portfolio_simulator への注入実装        | P6 classify_race_type 実装 / **P17: `POST /api/portfolio/mutation/preview` 着手** | `ev_adj *= kl_zone_multiplier(...)` 適用    |
| W6 火     | P3 decision_dataset_v0_2 列定義            | P6 単体テスト / **P17: preview / commit 2 段階分離（hash 強制）**                 | `decision_dataset_v0_2_column_order()` 定義 |
| W6 水     | P3 Shadow 開始（`kl_filter_enabled=true`） | P6 PortfolioParams 拡張 / **P17: 必須開示 3 項目算出ロジック**                    | Shadow run 起動                             |
| W6 木〜金 | P6 race_type 列付与の PR merge             | P3 Shadow 評価 / **P17: 影響プレビュー API 単体テスト**                           | `race_type` 列が candidate に出る           |

### 3.7 W7

| 日付      | 主タスク                          | 並走（Frontend 専属: **P17 Stage 1 旧 API 廃止予告**）                                     | 完了基準                       |
| --------- | --------------------------------- | ------------------------------------------------------------------------------------------ | ------------------------------ |
| W7 月     | P10 loss_reason_taxonomy 関数実装 | P6 race_type filter Shadow / **P17: `single_race_opt` 系 API に `Deprecation` ヘッダ追加** | 6 値分類関数の単体テスト PASS  |
| W7 火     | P10 per-horse one-hot 列追加      | P3 Shadow 第 2 週 / **P17: OpenAPI 同期 + frontend 型生成**                                | 6 + 3 列が Layer1 学習列に追加 |
| W7 水     | P10 WFwd 評価                     | P6 SKIP 件数集計 / **P17: バックエンド単体テスト全件 PASS**                                | Brier 改善確認                 |
| W7 木〜金 | P10 PR merge                      | **P17: Stage 1 PR レビュー対応**                                                           | —                              |

### 3.8 W8 — Gate 2 判定 / P17 Stage 1 完了

| 日付      | 主タスク                               | 並走（Frontend 専属: **P17 Stage 1 完了・Stage 2 着手**）                                     | 完了基準                          |
| --------- | -------------------------------------- | --------------------------------------------------------------------------------------------- | --------------------------------- |
| W8 月     | P12 NO_BET 透明化レポート出力          | P3 Shadow 4 週完了 / **P17: Stage 1 PR merge**                                                | `no_bet_breakdown` 出力           |
| W8 火     | **Gate 2 判定会議**                    | **P17: `frontend/src/app/v2/` 配下に新 UI スケルトン作成**（Stage 4 で `(operator)/` 昇格済） | Gate 2 通過証跡が evidence に保存 |
| W8 水     | 通過なら P3 signed_kl 本番化 PR        | **P17: PRO ダッシュボード コンポーネント雛形**                                                | —                                 |
| W8 木〜金 | P3 本番反映 / `kl_filter_enabled=true` | P-H2 configs/backtest 整理 / **P17: PRO ダッシュボード レイアウト v0.1**                      | symlink 整備完了                  |

### 3.9 W9 — P17 Stage 2 PRO ダッシュボード

| 日付  | 主タスク                             | 並走（Frontend 専属: **P17 Stage 2 PRO ダッシュボード**）              | 完了基準                          |
| ----- | ------------------------------------ | ---------------------------------------------------------------------- | --------------------------------- |
| W9 月 | P4 Firm α=0.10 Optuna run            | P8 Phase A 着手 / **P17: 理由ラベル Badge コンポーネント実装**         | Firm run 起動                     |
| W9 火 | P8 i body_weight_z_3runs Layer1 追加 | P9 race-meta 学習スクリプト / **P17: shrink フェーズインジケータ実装** | SHAP 確認                         |
| W9 水 | P8 ii jockey_change_direction 追加   | **P17: 週次サマリ表示実装**                                            | SHAP 確認                         |
| W9 木 | P4 Firm 結果集計 → 本番採用判定      | **P17: PRO ダッシュボード Storybook 個別表示**                         | `best_portfolio_config.toml` 更新 |
| W9 金 | 週次レビュー                         | **P17: PRO ダッシュボード PR レビュー依頼**                            | —                                 |

### 3.10 W10 — P17 Stage 2 PRO 1 レース

| 日付       | 主タスク                         | 並走（Frontend 専属: **P17 Stage 2 PRO 1 レース画面**）                | 完了基準          |
| ---------- | -------------------------------- | ---------------------------------------------------------------------- | ----------------- |
| W10 月     | P8 v distance_change_signed 追加 | P9 pace_scenario 学習開始 / **P17: 旧 `single_race_opt` 置換 UI 雛形** | SHAP 確認         |
| W10 火     | P8 vi style_consistency 追加     | **P17: 3 層 UX 配置（User/System/Output）実装**                        | SHAP 確認         |
| W10 水     | P8 vii rest_pattern 追加         | **P17: 内部数値の隠蔽（System 層はラベルのみ）**                       | SHAP 確認         |
| W10 木〜金 | Phase B 完了レポート             | P9 pace_scenario OOF 評価 / **P17: PRO 1 レース画面 Storybook + PR**   | ablation 証跡完了 |

### 3.11 W11 — P17 Stage 2 PLAY 全画面

| 日付       | 主タスク                               | 並走（Frontend 専属: **P17 Stage 2 PLAY セッション宣言・残額表示**）  | 完了基準          |
| ---------- | -------------------------------------- | --------------------------------------------------------------------- | ----------------- |
| W11 月     | P8 viii prev_time_delta 追加           | P5 Phase 5.A v0.2 列実装 / **P17: PLAY セッション宣言ダイアログ実装** | SHAP 確認         |
| W11 火     | P8 x form_peak_index 追加              | P5 v0.2 列書き出し / **P17: PLAY 残額表示画面実装**                   | SHAP 確認         |
| W11 水     | P8 ix odds_flow_signed (Decision のみ) | P11 DecisionInputContract / **P17: 自動セッション終了フロー**         | Layer1 禁止列追加 |
| W11 木〜金 | P5 v0.2 学習開始                       | P11 列追加完了 / **P17: 途中切替確認モーダル実装**                    | Brier 比較        |

### 3.12 W12 — Gate 3 判定 / P17 Stage 2 設定画面

| 日付       | 主タスク                                  | 並走（Frontend 専属: **P17 Stage 2 設定画面・影響プレビュー UI**） | 完了基準                          |
| ---------- | ----------------------------------------- | ------------------------------------------------------------------ | --------------------------------- |
| W12 月     | P5 v0.2 OOF 評価完了                      | P11 体重 z 追加 / **P17: 設定画面の 2 段階ガード UI 実装**         | Brier ≤ v0.1                      |
| W12 火     | **Gate 3 判定会議**                       | **P17: 影響プレビュー画面（必須開示 3 項目）実装**                 | Gate 3 通過証跡が evidence に保存 |
| W12 水〜金 | 通過なら P5 Stage 2 準備 / 不通過なら撤退 | **P17: 一時調整 UI（期限選択必須化）実装**                         | —                                 |

### 3.13 W13 — P17 Stage 2 監視画面・Stage 2 完了

| 日付       | 主タスク                   | 並走（Frontend 専属: **P17 Stage 2 監視画面・全画面結合**）              | 完了基準                          |
| ---------- | -------------------------- | ------------------------------------------------------------------------ | --------------------------------- |
| W13 月     | P4 Hard α=0.20 Optuna run  | P5 Stage 2 Shadow 開始 / **P17: 監視画面（mvp_weekly + auto-halt）実装** | Hard run 起動                     |
| W13 火〜水 | P4 Hard 結果集計 + 合議    | P5 4 段階閾値スイープ / **P17: 全画面結合・遷移確認**                    | 採用 / 撤退 / Firm 維持の三案比較 |
| W13 木〜金 | P4 結果反映 (Firm or Hard) | P5 disagreement 解析 / **P17: Stage 2 完了 PR・Stage 2 完走判定**        | —                                 |

> **W13 までに Stage 2 が完了しない場合**、Plan §10 合議事項 #18 で緊急合議: スコープ縮小（PRO mode 全画面 + PLAY セッション宣言のみ）か、Gate 4 通過判定を保留して次クォーター持ち越しか判定する。

### 3.14 W14 — P17 Stage 3 試用

| 日付       | 主タスク                            | 並走（Frontend 専属: **P17 Stage 3 運用責任者試用 1 週**） | 完了基準                   |
| ---------- | ----------------------------------- | ---------------------------------------------------------- | -------------------------- |
| W14 月     | P9 race-meta を Decision 層から読む | P5 Stage 2 評価続行 / **P17: 運用責任者試用開始**          | DECISION READ 01 / 02 実装 |
| W14 火〜水 | P9 + P5 連動の Shadow 評価          | **P17: 統計分離単体テスト全件 PASS 確認**                  | スコア寄与 evidence        |
| W14 木〜金 | P5 disagreement レポート完了        | **P17: `P17_ux_review_<yyyymmdd>.md` 起票・改修要否判定**  | レポート evidence          |

### 3.15 W15 — P17 Stage 4 リリース

| 日付       | 主タスク                                    | 並走（Frontend 専属: **P17 Stage 4 リリース手順**）                                                                  | 完了基準                                   |
| ---------- | ------------------------------------------- | -------------------------------------------------------------------------------------------------------------------- | ------------------------------------------ |
| W15 月     | **P5 Stage 3 合議**                         | **P17: `frontend/src/app/legacy/` 隔離・`(operator)/` 昇格**（**2026-05-27 完了**）                                  | 合議 4 条件 PASS / 不通過なら Stage 2 維持 |
| W15 火     | 通過なら本番 `decision_score_threshold > 0` | **P17: Stage 4 リリース完了** — `/pro`・`/play` 正本                                                                 | 本番反映                                   |
| W15 水     | 本番運用観察                                | **P17: `single_race_opt` 系 API を `410 Gone` で停止**                                                               | false negative rate < 5%                   |
| W15 木〜金 | 本番運用観察                                | **P17: 旧統計 `artifacts/legacy_single_race/<yyyymmdd>/` スナップショット保存・`webui-guide.md` v3.0 Stable 格上げ** | リリース完了                               |

### 3.16 W16 — Gate 4 判定 / P17 Stage 5 観察

| 日付       | 主タスク                                                                                     | 並走（Frontend 専属: **P17 Stage 5 観察 1 週**）             | 完了基準                                             |
| ---------- | -------------------------------------------------------------------------------------------- | ------------------------------------------------------------ | ---------------------------------------------------- |
| W16 月     | P14 計算時間ベンチマーク                                                                     | **P17: 新 PRO mode 統計 1 週分蓄積監視（n_bets ≥ 50）**      | 現行 × 1.3 以内                                      |
| W16 火     | **Gate 4 判定会議 + 四半期合議**                                                             | **P17: 新統計 forward 観察体制確立を Gate 4 通過判定に提示** | Gate 4 通過証跡（P17 リリース完了 + 観察体制を含む） |
| W16 水     | Gate 4 議事録に「新統計採用ゲート PASS / FAIL 確定は次クォーター四半期合議に持ち越し」と明記 | **P17: 旧 API アクセスゼロ確認・PLAY mode 混入ゼロ確認**     | —                                                    |
| W16 木〜金 | 完走レポート作成 + アーカイブ準備                                                            | **P17: Stage 5 完了レポート起票**                            | Plan §11.3 のアーカイブ手順実行                      |

## 4. クリティカルパス

### 4.1 加速（既定）

```text
A1: 層 B 9週バッチ + P3 実装 + 層 A 週1
A2: 層 B 中期4週 P1 判定 → ⅛ Kelly Prod GO + 層 A 週2
A5: Gate 1（B 3ストラタ + A 2週）→ ¼ Kelly
A3–A4: P3 Shadow B（実装は A1 済）
A8: Gate 2
A9: Gate 3
A10: P5 Shadow 4週（短縮不可）→ Gate 4
```

**最長拘束**: P5 Stage 3 の層 A **4 週**のみ。それ以外の Gate は **2 週 forward** で足りる（Plan §4.7.6）。

### 4.2 標準（16 週）

```text
W1: P1 Shadow 開始 → W3: ⅛ Kelly → W4: Gate 1 → W5: P3 → W8: Gate 2
→ W12: Gate 3 → W15: P5 Stage 3 → W16: Gate 4
```

並走（P2・P6・P10・P12・P13）はクリティカル外。**P17 は Frontend 専属クリティカルパス**として独立クリティカルパスを持つ（W1 Stage 0a 開始 → W15 Stage 4 リリース → W16 Stage 5 観察まで全 16 週）。

## 5. 並走可能タスクと独立性

次のタスクは互いに依存しないため、リソースに応じて並走できる。**P17 は Frontend 担当が専属で全 16 週を担当**することを前提とする。

| 並走グループ                           | タスク                                       | 制約                                                                                                          |
| -------------------------------------- | -------------------------------------------- | ------------------------------------------------------------------------------------------------------------- |
| G-A: W1–W4 の基盤グループ              | P1・P7・P2・P4 Baseline・P13                 | 同一 PR セット規律（P1 + P7）以外は独立                                                                       |
| G-B: W5–W8 の Zone × KL 系             | P3・P6・P10                                  | P3 が Shadow 4 週かかるため、P6・P10 を並走で消化                                                             |
| G-C: W9–W11 の暗黙知系                 | P8（順次）・P9                               | P8 は **1 特徴量ずつ**追加・SHAP 確認の規律を守る                                                             |
| G-D: W11–W12 の Decision 準備          | P5 Phase 5.A/5.B・P11                        | P11 は P5 Phase 5.A 完了後に v0.2 列を追記                                                                    |
| G-E: W13–W16 の本番化フェーズ          | P4 Hard・P5 Stage 2/3・P9 Decision 連動・P14 | P5 がクリティカルパス、他は並走                                                                               |
| **G-P17: W1–W16 の Web UI 全面新設計** | **P17 Stage 0a / 0b / 1 / 2 / 3 / 4 / 5**    | **Frontend 担当が専属で全 16 週担当。Backend 系と兼任不可（兼任時は W13 までに緊急合議 #18 でスコープ判断）** |

## 6. リスケジューリング・遅延対応

### 6.1 各 Gate の遅延許容範囲

| Gate   | 標準週 | 加速週 | 標準・許容遅延 | 加速・許容遅延 |
| ------ | ------ | ------ | -------------- | -------------- |
| Gate 1 | W4     | A5     | +1 週          | +0.5 週        |
| Gate 2 | W8     | A8     | +2 週          | +1 週          |
| Gate 3 | W12    | A9     | +2 週          | +1 週          |
| Gate 4 | W16    | A10    | +4 週          | +2 週          |

加速で **+1 週超**した Gate が 2 つ以上なら **標準 16 週トラックへ降格**する（checklist トラック選択を更新）。

### 6.2 Phase 単位の中止判断

各 Phase の中止判断は Plan §7.3 に従う。

| 状況                                                | 対応                                                                                                                                                                                             |
| --------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Gate 1 失敗 1 回                                    | 当該タスクを research レーンに戻し、ロードマップ続行                                                                                                                                             |
| Gate 1 失敗 2 連続                                  | 計画全体を見直し、Plan §5 の優先順位を入れ替え                                                                                                                                                   |
| Gate 1 未達                                         | `staking_mode=fixed` に戻し、auto-halt のみ残す。Optuna penalty α を半減                                                                                                                         |
| Gate 2 未達                                         | signed KL を Portfolio から外し、Decision のみで読む構成へ後退                                                                                                                                   |
| Gate 3 未達                                         | 当該特徴量を撤回（Plan §9 思想ロールバック）、Layer1 学習列から除去                                                                                                                              |
| Gate 4 未達                                         | Decision を Stage 2 に戻し、`decision_score_threshold=0` 復帰                                                                                                                                    |
| P17 UI 起因の誤判定（2 週連続）                     | 新 UI を `frontend/src/app/legacy/` に巻き戻し、`webui-guide.md` を Stable → Draft に降格。バックエンドの `no_bet_reason_*` 出力は維持                                                           |
| P17 統計汚染（PLAY mode 混入）                      | **最重大ロールバック条件**。新 UI を `frontend/src/app/legacy/` に巻き戻し、`webui-guide.md` を Stable → Draft に降格、`session_mode` フィルタ実装を緊急修正。混入データは本格モード統計から削除 |
| P17 Stage 2 遅延（W13 までに完了せず）              | Plan §10 合議事項 #18 で緊急合議。スコープ縮小（PRO mode 全画面 + PLAY セッション宣言のみ）か Gate 4 通過判定を保留して次クォーター持ち越しかを決定                                              |
| 旧 `single_race_opt` API 参照残存（リリース後検出） | `410 Gone` を維持しつつ運用ガイドで対応指示を明示。Stage 5 観察週中にバックエンド側で旧 API パスのアクセスログを監視                                                                             |
| 4 ゲート全敗                                        | 本ロードマップ全体を中止、Plan §7.4 P-H1〜P-H3 のみ別線で継続                                                                                                                                    |

### 6.3 凍結期間（オフシーズン）の取り扱い

JRA 開催が薄い期間（年末年始・夏季休止期間）は、運用指標（ROI / DD / n_bets）の集計サンプルが減るため Gate 判定が不安定になる。本ロードマップでは次の調整を許容する。

- オフシーズン期間中は Gate 判定を保留できる（次の本格開催再開週まで延期）。
- ただし、Phase の **実装作業**（コード・テスト・WFwd）は継続する。
- Shadow 評価期間がオフシーズンを跨ぐ場合、評価期間を 4 週 → 6 週に延長する。

## 7. 役割分担（参考）

| 役割                             | 主担当 Phase                                                                                                                                              | 主な責任                                                                                                                                                                                                                                                                                    |
| -------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 運用責任者                       | P1・P7・P5 Stage 3 合議・P12・**P17 Stage 3 試用 / Stage 4 リリース受け入れ**                                                                             | 本番反映の判断、auto-halt 復帰判断、合議の主催、UX 受け入れ試用                                                                                                                                                                                                                             |
| モデル責任者                     | P2・P3・P6・P8・P9・P10                                                                                                                                   | 特徴量・Layer1・race-meta の設計、ablation 証跡                                                                                                                                                                                                                                             |
| 思想責任者                       | Plan §6 棄却項目の守り、§9 ロールバック判断                                                                                                               | Doctrine 全 5 巻の解釈、思想 vs 数値の最終仲裁                                                                                                                                                                                                                                              |
| Optuna 担当                      | P4                                                                                                                                                        | α 段階遷移、best_portfolio_config の管理                                                                                                                                                                                                                                                    |
| Decision 担当                    | P5・P11                                                                                                                                                   | Decision 層配線、契約クラス、Stage 2/3 評価                                                                                                                                                                                                                                                 |
| **Frontend 担当（P17 専属）**    | **P17 全 Stage（0a 画面棚卸し / 0b 設計凍結 / 2 全画面実装 / 4 リリース手順）**                                                                           | `frontend/src/app/(operator)/`（正本 `/pro`・`/play`）+ `frontend/src/components/v2/`。Stage 4 で旧 UI を `frontend/src/app/legacy/` に隔離済み。`webui-guide.md` v3.0 Stable 同期                                                                                                          |
| **バックエンド担当（P17 専属）** | **P17 Stage 1 全期間（`session_mode` 配線・`var/play_mode/` 別ストレージ・統計分離フィルタ・影響プレビュー API・旧 API 廃止予告）** — **2026-05-27 完了** | `var/play_mode/<session_id>/` の新設、本格モード集計から PLAY mode 除外、`POST /api/portfolio/mutation/preview`、preview / commit 2 段階分離（hash 強制）、`single_race_opt` **410 Gone**（Stage 4）、単体テスト（`test_play_session_isolation.py` / `test_portfolio_mutation_preview.py`） |
| インフラ・運用                   | 監視ダッシュボード、週次レポート、CI/CD                                                                                                                   | P13 ダッシュボード、各 Phase 完了時の同期 PR                                                                                                                                                                                                                                                |

3 名以下の小規模チームでは「運用 + モデル」「Decision + Optuna」「思想 + インフラ」のように兼任する。**思想責任者だけは独立確保**（Plan §17.3 三者合議の独立性確保のため）が望ましい。**P17 は Frontend 担当・バックエンド担当の 2 名が専属で全 16 週担当する前提**である。Backend 系（P1–P15）との兼任は推奨せず、兼任を許容する場合は W13 までに緊急合議 #18 でスコープ縮小（PRO mode 全画面 + PLAY セッション宣言のみ）か持ち越し判断を行う。**P17 統計分離の単体テストと差分レビューは必ず別担当が行う**（自己レビュー回避）。

## 8. リソース計画

### 8.1 計算リソース

| Phase            | 主な計算リソース要件                                              |
| ---------------- | ----------------------------------------------------------------- |
| P4 Optuna        | trial 500〜2000 × α 段階 4 段階 = 2000〜8000 trial / Optuna study |
| P5 v0.2 学習     | LightGBM 単体（数分〜数十分）                                     |
| P8 暗黙知        | 各特徴量 WFwd × 9 = LightGBM × 12 ヶ月 × 9 回                     |
| P9 race-meta     | LightGBM × 5 値分類 + 連続値回帰 × 12 ヶ月                        |
| P14 PL Portfolio | MC サンプル 1000〜5000 × レース数 × WFwd 期間                     |

Optuna は本番マシン以外（オフライン）で走らせ、結果 TOML だけ本番反映する。

### 8.2 ストレージ要件

| アーティファクト                   | 期間あたり概算サイズ        |
| ---------------------------------- | --------------------------- |
| `artifacts/portfolio_sim_shadow/`  | 1 GB / Phase                |
| `artifacts/wfwd/`                  | 500 MB / Phase              |
| `artifacts/portfolio_opt/`         | 200 MB / Optuna run         |
| `artifacts/monitoring/mvp_weekly/` | 1 MB / 週                   |
| `docs/analysis/evidence/`          | 100 KB / Phase 完了レポート |

合計で 16 週 × 5 GB 程度を見込む。

## 9. 進捗追跡

### 9.0 現在地（2026-06-08）

W0（2026-05-25 キックオフ）から **実装・層 B は計画超過で完了**。**層 A W1=2026w23 完走** · Gate 1–3 **1/2 週** · **W2=2026w24 DB 待ち**。

| 領域               | 状態                                                                                          | 根拠                                                                                                                                                                                   |
| ------------------ | --------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **層 B 実装**      | P2/P3/P6/P10/P12/P13 Merge GO 済。P8/P11/P14 層 B 完了                                        | checklist §0.1 / §2                                                                                                                                                                    |
| **本番 prod**      | **P1 ⅛ Kelly + P3 kl_filter + C#25** ON。race_type / decision threshold / Firm α は OFF       | [P3 prod go](../../docs/analysis/evidence/doctrine_integration_P3_prod_go_20260527.md) · [C25 prod go](../../docs/analysis/evidence/doctrine_integration_bet_type_spec_prod_go_20260602.md) |
| **P17**            | Stage 5 **4b 完走**（2026-06-08）                                                             | [w23 monitor](../../docs/analysis/evidence/p17_stage5_w23_monitor_20260608.md)                                                                                                         |
| **Gate 正式**      | W1 完走 · **W2=w24 待ち** · セッション B は w23–w24 連続 2 週 PASS 後                         | [gate1 forward](../../docs/analysis/evidence/doctrine_integration_gate1_forward_20260608.md)                                                                                           |
| **Phase T**        | Release B live micro **準備完了** · 手動購入ログ運用待ち                                      | [readiness](../../docs/analysis/evidence/phase_t_release_b_live_micro_experiment_readiness_20260608.md)                                                                                |
| **加速カレンダー** | A1=2026-06-01 起算。W2 以降は w24 DB 到達後の層 A 週次                                        | §3A                                                                                                                                                                                    |

**次のクリティカルパス**: (1) **w24 DB 到達** → P0-A 全鎖 + `run_doctrine_layer_a_weekly.sh 2026w24` (2) **Gate 1 セッション B**（w23–w24 連続 2 週 PASS 後） (3) **Release B live micro** 開催日の手動購入ログ運用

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
