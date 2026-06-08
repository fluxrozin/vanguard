# 戦略とロードマップ（統合版）

## 目次

- [本書の位置づけ](#本書の位置づけ)
- [現在地（2026-06-05 更新）](#現在地2026-06-05-更新)
- [次担当への最短導線](#次担当への最短導線)
- [戦略方針](#戦略方針)
- [Doctrine Integration 優先度](#doctrine-integration-優先度)
- [採用ゲート](#採用ゲート)
- [優先度バックログ（P0〜P4）](#優先度バックログp0p4)
- [マイルストーン（M0〜M7）](#マイルストーンm0m7)
- [運用準備チェック](#運用準備チェック)
- [成果物契約と正本同期](#成果物契約と正本同期)
- [履歴参照](#履歴参照)

---

## 本書の位置づけ

| 役割             | 正本                                                                           |
| ---------------- | ------------------------------------------------------------------------------ |
| 中長期方針       | **本書** — North Star・採用ゲート・マイルストーン                              |
| ドキュメント同期 | [`docs-sync.md`](docs-sync.md) — トリガー × 更新先の正本                       |
| 直近キュー       | [`execution-backlog.md`](execution-backlog.md) — 当週タスク・コマンド          |
| 運用手順         | [`operations-guide.md`](operations-guide.md) — P0-A 全鎖・停止・復旧           |
| Layer1/Decision  | [`layer1-decision-layer-spec.md`](../spec/layer1-decision-layer-spec.md)       |
| Doctrine 計画    | [`doctrine-integration-plan.md`](../../work/plan/doctrine-integration-plan.md) |

---

## 現在地（2026-06-05 更新）

### サマリ

| 領域              | 状態                                                                                                                | 正本                                                                                                                                                                                                                                                                                   |
| ----------------- | ------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Web UI（P17）** | v3.0 Stable — **`/` のみ** 正本。legacy UI **ソース削除済**（AUD-11 · `/legacy/*` は 301）。Stage 5 **4b w23 待ち** | [`webui-guide.md`](../spec/webui-guide.md) · [`doctrine_integration_P17_legacy_ui_removal_20260604.md`](../analysis/evidence/doctrine_integration_P17_legacy_ui_removal_20260604.md) · PLAY 廃止 [`play_mode_removal_20260604.md`](../analysis/evidence/play_mode_removal_20260604.md) |
| **戦術 v3**       | O3 条件付き staging GO · **O2 フォロー M6 完走** · staging **Phase Q Q6 まで pause** · 本番 flag / TP-O5 凍結       | [`tactic-preset-v3-design-plan.md`](../../work/plan/tactic-preset-v3-design-plan.md) · [`tactic_preset_v3_o2_followup_20260604.md`](../analysis/evidence/tactic_preset_v3_o2_followup_20260604.md)                                                                                     |
| **Phase Q**       | **Q1–Q7 完走 · NO-GO クローズ** · 封印窓 **2026-01〜03**（858 レース · 診断専用）                                   | [`v36_phase_q_execution_remediation.md`](../../work/plan/v36_phase_q_execution_remediation.md) · [`phase_q_q7_no_go_closure_20260605.md`](../analysis/evidence/phase_q_q7_no_go_closure_20260605.md) · backlog **AUD-27**                                                              |
| **Phase R**       | **administrative_ng_close** · R5-final **deferred**                                                                 | [`phase_r_r6_closure_minutes_20260605.md`](../analysis/evidence/phase_r_r6_closure_minutes_20260605.md) · **AUD-28 closed**                                                                                                                                                            |
| **Phase T**       | **conditional_active** · **Release B 最短**（07）/ **Release C**（10+）· **c8 = research baseline**                 | [`v38_phase_t_strong_l1_rebuild.md`](../../work/plan/v38_phase_t_strong_l1_rebuild.md) · **AUD-29**                                                                                                                                                                                    |
| **認証**          | Google OAuth + per-user 予算。CF Access **廃止済**（2026-05-29）                                                    | [`operations-guide.md`](operations-guide.md) §5.9                                                                                                                                                                                                                                      |
| **Doctrine 層 B** | P1–P17 コード **Merge GO 済**（P15 凍結）。**本番未反映**: ¼ Kelly · zone · Firm · Decision thr · race_type         | [`doctrine-integration-checklist.md`](../../work/plan/doctrine-integration-checklist.md) §0.1–§0.2 · [監査](../../work/review/plan_implementation_audit_20260603.md)                                                                                                                   |
| **Doctrine 層 A** | P0 **w22 完走** · W1=w23 **`w1_ready=false`** · Gate 1–4 **未正式**                                                 | [`execution-backlog.md`](execution-backlog.md) §未完了キュー                                                                                                                                                                                                                           |
| **C#25**          | NAS prod **反映済** · **C25-GO-2 forward 目視 w23 待ち**                                                            | [prod GO](../analysis/evidence/doctrine_integration_bet_type_spec_prod_go_20260602.md)                                                                                                                                                                                                 |
| **戦術 v2**       | 実装完了 · env フラグ削除未着手（**TP-O5** · v3 本番 GO 後）                                                        | [`tactic-preset-redesign-plan.md`](../../work/plan/tactic-preset-redesign-plan.md)                                                                                                                                                                                                     |
| **v3.1 研究**     | G2 §10.1 PASS · **Phase N NG クローズ (N4)** · Phase M 日次観測                                                     | [`layer1_t6_n4_gate_decision_20260603.md`](../analysis/evidence/layer1_t6_n4_gate_decision_20260603.md) · **E5 再開不可**                                                                                                                                                              |
| **OTP**           | C/D3 本番配線済 · E **本番 No-Go**                                                                                  | [`odds-time-pipeline-design.md`](../spec/odds-time-pipeline-design.md)                                                                                                                                                                                                                 |
| **品質**          | 実装監査 **91% コード / 58% 本番**（2026-06-03）                                                                    | [`plan_implementation_audit_20260603.md`](../../work/review/plan_implementation_audit_20260603.md)                                                                                                                                                                                     |

### 直近で確定した運用事実（2026-05-27 〜 2026-06-02）

1. **P17 Stage 4 リリース**（2026-05-27）— `(operator)/` 昇格 · legacy 隔離 · 旧 API 410
2. **P13 ダッシュボード統合**（2026-05-28）— `V2DoctrineAlignmentPanel` を `/` へ統合
3. **マルチユーザー本番切替**（2026-05-29）— Phase 5 条件付き GO · per-user 予測
4. **戦術 v2 完了**（2026-05-30）— Gate 2 条件付き GO staging
5. **OTP D3 運用締め**（2026-06-01）— Meta live τ 入り · 週次 t6 と本番 τ の二系統並走
6. **OTP E Sprint 3**（2026-06-01）— 軌道特徴 R&D 完了 · **本番 Stage1/Meta 配線見送り**
7. **P0 w22 全鎖**（2026-06-01）— [`p0a_w22_prep_20260601.md`](../analysis/evidence/p0a_w22_prep_20260601.md)
8. **C#25 BetTypeSpec NAS prod**（2026-06-02）— 案 C · C25-GO-1 完了
9. **層 B+ w22 Shadow 準備**（2026-06-02）— DB 待ち期ルーチン完走（Gate 非カウント）
10. **PLAY 廃止・URL `/` 根統一**（2026-06-04）— §6.31–§6.32
11. **P17 legacy UI 削除**（2026-06-04）— AUD-11 · §6.33
12. **戦術 v3 O2 フォロー M6**（2026-06-04）— H2 historical PASS · §6.34
13. **pro_preset_quint 長期 BT**（2026-06-04）— 4198 レース · 全系 ROI<100% · **Phase Q 起票**
14. **Phase Q Q1–Q7 完走 · NO-GO クローズ**（2026-06-05）— 執行層だけでは封印窓突破不可
15. **Phase R administrative NG close**（2026-06-05）— R5-final **deferred**
16. **Phase T conditional_active** — Release A/B/C · 最短 **Release B**

### 残タスク（戦略レベル）

| 優先   | 内容                                                                  | 種別         | トリガ                                    |
| ------ | --------------------------------------------------------------------- | ------------ | ----------------------------------------- |
| **P0** | **Phase T T0–T4** — 評価設計・市場 baseline・L1 再設計                | 研究         | **即時**（conditional_active）            |
| **P0** | **Release B** — admin-only experimental                               | 研究・運用   | T-X1〜X3 · **2026-07 中旬想定**           |
| P1     | **R5-final post-close audit**                                         | 研究         | **6 月 OOF 到着**（採用判断は変更しない） |
| P1     | **Release C** — 正式本番                                              | 本番         | **T-G6** · 新 sealed holdout · **10月+**  |
| P0     | **層 A W1 本実行** — Gate 1–4 正式の前提                              | 運用         | `w1_ready=true`                           |
| P0     | **P0-A / L1 w23 全鎖**                                                | 運用         | 同上                                      |
| P0     | **P17 Stage 5** — 4b 本番 410 ログ · 新 PRO 統計 1 週                 | 運用         | w23 週次完走後                            |
| P0     | **C25-GO-2** — BetTypeSpec forward 目視                               | 運用         | w23 P0-A 後                               |
| P1     | **本番 TOML 5 件** — ¼ Kelly · zone · Firm · Decision thr · race_type | 本番未反映   | Gate 1–4 正式後（個別条件は §0.2）        |
| P1     | **自動予測** — 初回 `success` / t6 retry                              | 運用         | **開催日**                                |
| P1     | **v31 Phase N** — 戦略層 remediation                                  | 研究         | ✅ **NG クローズ** (N4) · E5 不可         |
| P1     | **v31 Phase N4** — D6 gate 再判定 · Phase N クローズ                  | 研究         | ✅ 完走                                   |
| P1     | **v31 Phase N2** — basket overlay オフライン BT                       | 研究         | ✅ 完走 · **次: N3**                      |
| P1     | **v31 Phase N1** — funnel counterfactual 診断                         | 研究         | ✅ 完走                                   |
| P1     | **v31 I5** — 4 preset 再 BT · D6 ゲート再判定                         | 研究         | ✅ 完走 · ゲート NG → Phase N へ          |
| P2     | **TP-O5** — 戦術 v2 フラグ削除                                        | コード整理   | Gate2 + 2 週無障害                        |
| P2     | **C#19** — 最大連敗 UI                                                | 新機能       | 2026-09 合議                              |
| —      | **Decision `threshold>0`**                                            | 本番禁止継続 | Gate 4 PASS まで Shadow のみ              |
| —      | **v31 本番採用 / freeze**                                             | 禁止継続     | **Phase T T-G6 PASS** + 合議まで          |
| —      | **c8 本番候補扱い**                                                   | 禁止継続     | **research baseline**（管理者限定実験可） |
| —      | **Phase S 緊急載せ替え**                                              | 起票不要     | Phase T で本格再設計                      |

詳細 ID 一覧: [`execution-backlog.md`](execution-backlog.md) §未完了キュー · checklist §0.2。

**DB 待ち以外で消化済み**: 層 B+ プローブ · preflight · w23 dry-run · w22 Shadow 差分 · zone_share 集計 · PLAY 分離 pytest（[証跡](../analysis/evidence/doctrine_integration_layer_b_plus_w22_shadow_prep_20260602.md)）。

### 日次オペ（DB 未到達期）

```bash
env -u DB_HOST -u DB_PORT -u DB_NAME -u DB_USER -u DB_PASSWORD \
  uv run task analysis:probe-doctrine-forward-weeks
env -u DB_HOST -u DB_PORT -u DB_NAME -u DB_USER -u DB_PASSWORD \
  uv run task analysis:probe-p6-skip-races
```

正本: `artifacts/monitoring/doctrine_layer_a/forward_week_probe_latest.json`

---

## 次担当への最短導線

1. [`execution-backlog.md`](execution-backlog.md) 冒頭 **「今週の優先タスク」**
2. `forward_week_probe_latest.json` — `p0_ready` / `w1_ready`
3. 本書 **「現在地」** — 層 A / P17 / 自動予測の待ち状態
4. **w23 到達後**: [`operations-guide.md`](operations-guide.md) §3.1.1 → [`execution-backlog.md`](execution-backlog.md) P0-B.1 → `run_doctrine_layer_a_weekly.sh 2026w23`
5. 実行後: `mvp_weekly/` · checklist · `execution-backlog.md` を更新

**Layer1 研究**: A2 前走 ON は **打ち切り**。**次レーン = Phase T conditional_active** · 最短 **Release B** · **c8 = research baseline**。並行: P0 / Doctrine · Phase M shadow。

---

## 戦略方針

**開発主軸**: **Layer1（能力）と Decision（買い判断）の分離** — 禁止リスト保守・Decision 設計。週次 P0 は運用品質ゲート。**確定後オッズを Layer1 学習行列に混ぜる変更**は [`layer1-decision-layer-spec.md`](../spec/layer1-decision-layer-spec.md) §3–§4 と合議を先に満たすこと。

### North Star

1. **再現可能性** — 実行時点で利用可能な情報のみ
2. **収益性** — `roi_proxy_corrected >= 1.00`
3. **生存性** — `max_drawdown >= -0.20`（単券種）/ `>= -0.30`（複合。帯改定は [`p42_t2_6b`](../analysis/evidence/p42_t2_6b_adoption_gate_numeric_closure_20260411.md) 手順で合議）
4. **安定性** — seed・期間・券種差分で崩壊しない
5. **運用性** — Web UI / CLI で週次運用を再現可能

### 凍結項目

- 調教タイム系特徴量（Doctrine 期間中）
- 実ブローカ発注 API
- A2 棄却項目（`roi_proxy_weight` linear/sqrt 等）— P5-1 完了まで再挑戦禁止（`feature-selection-protocol.md` §6.1）

---

## Doctrine Integration 優先度

**正本**: [`doctrine-integration-plan.md`](../../work/plan/doctrine-integration-plan.md) · [`doctrine-integration-checklist.md`](../../work/plan/doctrine-integration-checklist.md) · 直近 [`execution-backlog.md`](execution-backlog.md)

| 優先 | Phase / トラック            | 状態（2026-06-02）                                                            |
| ---- | --------------------------- | ----------------------------------------------------------------------------- |
| P0   | 層 A forward（Gate 1 正式） | P0 w22 **完走** · 層 B+ **準備完走** · W1=w23 **DB 待ち**（`w1_ready=false`） |
| P0   | C#25 BetTypeSpec 案 C       | **NAS prod 反映完了** · C25-GO-2 forward **w23 待ち**                         |
| P0   | P17 Stage 5 観察            | **継続中** — Stage 4 リリース済 · 新 PRO 統計 1 週待ち                        |
| P0   | P1 ⅛ Kelly · P7 auto-halt   | **本番反映済** · Gate 1 正式は層 A 2 週 PASS 後                               |
| P1   | 戦術 v2（`TacticProfile`）  | **実装完了** · Gate 2 条件付き GO staging · O5 観察中                         |
| P1   | マルチユーザー + 自動予測   | Phase 0–5 実装済 · Phase 5 **GO**（AUD-5 2026-06-08）                         |
| P1   | OTP                         | C/D3 本番配線済 · **E 本番 No-Go**（研究のみ）                                |
| P2   | P5 Decision threshold>0     | **Phase 5.D 延期** · Shadow 層 B 完走済                                       |
| P2   | Gate 2–4 正式               | 下書き起票済 · forward 週 PASS 後に合議                                       |

**検証層の規律**（Plan §4.7）: 層 B / B+ の PASS は **Gate 正式の代替にならない**。過去週の forward 前倒し（w19/w20 事例）は **観測 replay のみ** — [revert 証跡](../analysis/evidence/doctrine_integration_forward_week_revert_20260525.md)。

**中止条件**（Plan §7.3）: 3 Gate 連続不通過でロードマップ中止検討。P17 統計汚染（旧 PLAY 混入等）は最重大ロールバック（`operations-guide.md` §5.8）。PLAY モードは 2026-06-04 廃止済 — 防御は `pro_mode_stats_filter` で維持。

---

## 採用ゲート

### 共通

- `roi_proxy_corrected >= 1.00`
- `max_drawdown >= -0.20`（単券種）/ `>= -0.30`（複合 · API **8 BetType** · 枠連重みあり）
- `n_bets >= 150`
- seed / 期間差分で崩壊しないこと

### 券種別（P4-2 · T2-8 要約）

**判定順**: L1 執行非依存比較 → L2 母数ゲート → L2 収益（`roi_on_stake` / `roi_slippage_3pct`）→ L2 安定（early/late）→ `hit_rate` 補助。

**二層運用（v2.1）**: 主軸4券と非主軸4券の TOML 生`w` 比 **0.7 : 0.3**（2026-04-26 合議）。L2c **`show`/`wide` 各 200 円**は **2026-04-29 維持確定**。

正本: [`future-work-track.md`](../spec/future-work-track.md) §4.4 · [`p42_t2_8_v2`](../analysis/evidence/p42_t2_8_v2_primary_bet_type_selection_l1_l2_20260426.md) §5.1.2

### 運用 SLO（要約）

日次停止 · 補正係数ドリフト（warn/stop）· 週次停止（母数不足・DD 悪化）。復旧は自動解除せず、原因・是正・再実行を記録する。

---

## 優先度バックログ（P0〜P4）

実施順の正本は [`execution-backlog.md`](execution-backlog.md)。

| 区分   | 内容                                                                                                                      |
| ------ | ------------------------------------------------------------------------------------------------------------------------- |
| **P0** | **新週到達後のみ** — 週次再実行 · `recommended_action` / rollback 確認 · `progress.json` 更新                             |
| **P1** | 監査・深化（定例義務なし）— 多週 shadow · メタ再学習 · 閾値合議                                                           |
| **P2** | 運用強化 — P4-1 多モデル集約 · P2-7 Step5 運用証跡 · `single_race_opt` は **P17 で廃止済**                                |
| **P3** | 研究 — P3-3 完了 · P3-4 主系昇格保留 · P3-5/6 は採用ライン到達済                                                          |
| **P4** | 中長期 — P4-1〜5 **2026-04-11 完了**（[`future-work-track.md`](../spec/future-work-track.md)）· P5-1 異種アンサンブル研究 |

**運用ポリシー**: 新週未到達週にカレンダー区切りだけで週次を繰り返すことは**不要**。検証はバックテスト・感度を主とする（`execution-backlog.md`「運用ポリシー」）。

---

## マイルストーン（M0〜M7）

| MS  | 名称                   | 状態                                                | 証跡                                                                                             |
| --- | ---------------------- | --------------------------------------------------- | ------------------------------------------------------------------------------------------------ |
| M0  | 基線固定               | **完了**                                            | 採用ゲート文書同期                                                                               |
| M1  | 単勝運用安定化         | **完了**（2026-04-11）                              | [`m1_m5_closure`](../analysis/evidence/m1_m5_product_ops_milestone_closure_20260411.md) §3       |
| M2  | 最低券種セット         | **完了**                                            | 同 §4                                                                                            |
| M3  | 連系券種・API 8 券種   | **完了**                                            | 同 §5 · 枠連本番重み 2026-04-11                                                                  |
| M5  | Web UI 完全運用化      | **完了** → **P17 で全面刷新**（2026-05-27 Stage 4） | 同 §6 · [`P17_stage4`](../analysis/evidence/doctrine_integration_P17_stage4_release_20260527.md) |
| M6  | P4 トラック（P4-1〜5） | **完了**（2026-04-11）                              | [`p44_p45_closure`](../analysis/evidence/p44_p45_p4_track_closure_20260411.md)                   |
| M7  | P5-1 異種アンサンブル  | **研究中**（2026-04-19 起票）                       | [`future-work-track.md`](../spec/future-work-track.md) §8                                        |

詳細タスクは [`future-work-track.md`](../spec/future-work-track.md) を正本とする。

---

## 運用準備チェック

### T67 主レーン

1. 週次 primary: `meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13.toml`（当週パラメータは [`execution-backlog.md`](execution-backlog.md) P0-B.1）
2. `phase2_unlock_min_bets`: **150**
3. `run_meta.json` と `mvp_weekly/<week>.json` の gate 整合を確認

### トラック A〜D（要約）

| トラック | 目的                                                                                                         |
| -------- | ------------------------------------------------------------------------------------------------------------ |
| **A**    | メタ CSV を T67 第1段 predictions に整合                                                                     |
| **B**    | Stage1 推論バンドル（B-1 近似 / B-2 本番同等）— 手順正本 [`operations-guide.md`](operations-guide.md) §5.1.4 |
| **C**    | 週次パイプライン接続 · shadow 比較                                                                           |
| **D**    | 採用設定を guide/spec へ同期 · evidence 1 枚                                                                 |

### ガードレール

- 各**新週**で `recommended_action != stop` を確認
- `rollback_guardrail_streak` · `guardrail_reasons` · `no_bet_rate` を同時監査

### single_race_opt（廃止 · 履歴）

**2026-05-27 以降**: PRO 戦術は `pro_race_tactic` + `TacticProfile`。`GET/PUT .../single-race-*` は **410 Gone**。legacy 監査手順は [`archived-logs.md`](../history/archived-logs.md) を参照。

### Phase D（研究履歴）

オッズ帯整合レーン（D-1〜D-3）は採用ゲート未達。**現行 primary は `v1_w13` TOML** に整理済み。研究レーンと本番レーンを混同しない（[`archived-logs.md`](../history/archived-logs.md) Phase D 節）。

---

## 成果物契約と正本同期

### 常時更新対象

1. 設定: `configs/backtest/*.toml` · `configs/portfolio/*.toml`
2. 実行メタ: `run_meta.json` · `progress.json` · `mvp_weekly/<week>.json`
3. 比較: `shadow_comparison/` · `portfolio_sim_shadow/`
4. 文書: 本書 · `execution-backlog.md` · `operations-guide.md` · `docs/spec/*` · `docs/README.md`

### 正本同期

券種・指標・停止条件・フェーズ判定・P0 完走・Doctrine GO 等の**更新先一覧**は [`docs-sync.md`](docs-sync.md) を正本とする。T3-5 索引: [`m6_followup_closure`](../analysis/evidence/m6_followup_closure_20260410.md) §3。

---

## 履歴参照

2026-04-28 以前の詳細（T2-8v2 · 確定オッズ strict · 多週 shadow · P2/P3 トラック完了経緯）は以下に移管済みである。本書では**現行本番の前提として有効な結論のみ**「現在地」「採用ゲート」に残す。

| 内容                                   | 参照                                                                                                                       |
| -------------------------------------- | -------------------------------------------------------------------------------------------------------------------------- |
| ドキュメント更新トリガー               | [`docs-sync.md`](docs-sync.md)                                                                                             |
| 時系列経緯・再現コマンド・Phase D 詳細 | [`archived-logs.md`](../history/archived-logs.md)（**2026-04-11 以前・追記禁止**）                                         |
| 2026-03 以降の節目要約                 | [`results-history.md`](../history/results-history.md) §6（**§6.24–§6.28** が直近）                                         |
| 実行コマンド索引                       | [`execution-backlog.md`](execution-backlog.md)「実行コマンド」                                                             |
| Layer1 A2 研究（H1–H72）               | [`a2_prev_research`](../analysis/evidence/a2_prev_research_hypotheses_and_h1_verify_20260424.md) — **2026-04-29 打ち切り** |
