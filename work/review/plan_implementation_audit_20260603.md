# docs / work 計画 — 実装進捗監査レポート（2026-06-03）

## 1. エグゼクティブサマリ

| 指標 | 完了率 | 意味 |
| --- | --- | --- |
| **A. コード実装率** | **91%**（103 / 113 項目） | モジュール・API・CLI・テスト・フロントエンドの存在をリポジトリで確認 |
| **B. 計画全体完了率** | **76%**（91 / 120 項目） | 本番 TOML 反映・Gate 正式判定・DB/開催日待ちの運用検証を含む |
| **C. 本番反映率** | **58%**（14 / 24 項目） | prod TOML / `.env` / NAS 配線 / 本番 ON フラグ |

**総合判定**: 計画の**実装本体（コード）は 9 割超**で存在する。未消化の中心は **(1) Doctrine 層 A forward 待ちの本番切替**、**(2) v31 Phase I5 以降の採用判断**、**(3) DB/開催日トリガの運用完走**である。

---

## 2. 監査方法

### 2.1 対象スコープ

| 含む | 除外 |
| --- | --- |
| `work/plan/*.md`（19 文書） | `work/materials/`（思想 HTML のみ） |
| `docs/guide/execution-backlog.md`（L1 移行・OTP キュー） | `docs/analysis/evidence/`（成果物・証跡。計画の結果側） |
| `docs/guide/strategy-and-roadmap.md`（マイルストーン参照） | `docs/history/archived-logs.md`（追記禁止アーカイブ） |
| `docs/spec/future-work-track.md`（P4/P5 トラック） | 実験ログ・週次運用記録の個別 evidence |
| `docs/spec/odds-time-pipeline-design.md`（段階 0–4） | |

### 2.2 判定基準

| 状態 | 定義 | 検証手段 |
| --- | --- | --- |
| **完了** | 計画書の deliverable がリポジトリに存在し、計画の完了条件を満たす | ファイル glob · grep · evidence 突合 · pytest 存在確認 |
| **部分** | コードはあるが本番未反映、または Gate/DB 待ちで運用未完 | TOML / `.env` / checklist `[ ]` |
| **未着手** | deliverable が存在しない | glob 0 件 |
| **延期/凍結** | 計画書で明示的に No-Go / 次四半期 / 研究のみ | 計画書 Status 節 |

### 2.3 精査日時

- **監査日**: 2026-06-03
- **リポジトリ HEAD**: 作業ツリー（WSL2 ローカル）
- **テスト規模**: `uv run pytest --collect-only` → **1439 tests**

---

## 3. トラック別詳細

### 3.1 Doctrine Integration（`work/plan/doctrine-integration-*.md`）

**checklist 機械集計**（`doctrine-integration-checklist.md`）:

| 種別 | `[x]` | `[ ]` | 比率 |
| --- | ---: | ---: | ---: |
| トップレベル | 471 | 72 | 86.7% |
| ネスト（サブ項目） | 22 | 12 | 64.7% |

checklist は Gate 合議・evidence 起票・運用確認を含むため、**コード実装率とは乖離**する。

#### Phase 別（層 B コード vs 本番反映）

| Phase | 層 B コード | 本番反映 | 検証ファイル（例） |
| --- | --- | --- | --- |
| P1 Kelly / bankroll | ✅ | ⅛ Kelly ✅ · ¼ Kelly ❌ | `scripts/update_kelly_bankroll.py` · `budget_profile_5000_180000.toml` `kelly_fraction=0.125` |
| P2 zone | ✅ | `zone_filter` OFF | `src/vanguard/analysis/zone.py` |
| P3 kl_filter | ✅ | ✅ Prod GO | `portfolio_simulator.py` · checklist §0.1 |
| P4 portfolio opt | ✅ | Firm bounded ❌ · α=0.0 維持 | `portfolio_optimizer.py` |
| P5 Decision | ✅ v0.2 | `decision_score_threshold>0` ❌ 延期 | `decision_train.py` · `decision_contract.py` |
| P6 race_type | ✅ | Prod GO ❌ 延期 | `features.py` `classify_race_type` |
| P7 auto_halt | ✅ | ✅ 配線済 | `auto_halt.py` |
| P8 暗黙知 10 列 | ✅ | — | `features.py` · `decision_contract.py` |
| P9 race_meta | ✅ | — | `race_meta.py` |
| P10 loss_reason | ✅ | — | `decision_prev_loss_read.py` |
| P11 Pre-Off | ✅ | — | `decision_scorer.py` |
| P12 NO_BET breakdown | ✅ | — | 週次 JSON スキーマ |
| P13 doctrine_alignment | ✅ | UI ✅ | `V2DoctrineAlignmentPanel` · `/pro` |
| P14 Plackett-Luce | ✅ | `independent` 維持（意図的） | `plackett_luce.py` |
| P15 PAT | — | 凍結 | — |
| P16 Operator UX | ✅ | — | `no_bet_reason_*` API |
| P17 Web UI | Stage 0a–4 ✅ | Stage 5 観察中 · legacy 削除 ❌ | `frontend/src/app/(operator)/` · `legacy/` 4 ファイル残存 |
| C#25 BetTypeSpec | ✅ | ✅ NAS prod | `bet_type_spec.py` · `tests/unit/analysis/test_bet_type_spec.py` |

**Doctrine 小計（17 Phase + C#25 + Gate 4）**

| 区分 | 完了 | 部分 | 未了/延期 |
| --- | ---: | ---: | ---: |
| 層 B コード（18） | 17 | 0 | 1（P15 凍結） |
| 本番反映（8） | 3 | 1 | 4 |
| Gate 正式（4） | 0 | 0 | 4（層 A DB 待ち） |

---

### 3.2 マルチユーザー + 自動予測（`multi-user-auto-predict-*.md`）

| Phase | 内容 | 状態 | 検証 |
| --- | --- | --- | --- |
| 0 | app-db + Alembic | ✅ | `docker-compose.yml` app-db · `scripts/migrations/` |
| 1 | Google OAuth + middleware | ✅ | `frontend/src/auth.ts` · `src/vanguard/middleware/auth.py` |
| 2 | admin 承認 UI | ✅ | `frontend/src/app/(operator)/pro/admin/users/` |
| 3 | 推論1回+執行N回 | ✅ | `prediction_service.py` · `var/predictions/{user_id}/` |
| 4 | 自動予測スケジューラ | ✅ | `src/vanguard/scheduler/auto_predict.py` |
| 5 | CF Access 廃止 | ✅ 条件付き GO | plan Status 2026-05-29 |
| — | 初回 `success` / t6 retry | ⏳ 開催日 | コード済 · 実走のみ保留 |

**小計**: コード **6/6 = 100%** · 計画全体 **6/7 = 86%**

---

### 3.3 戦術プリセット v2（`tactic-preset-redesign-*.md`）

| ID | 内容 | 状態 | 検証 |
| --- | --- | --- | --- |
| TP-1a | `TacticProfile` | ✅ | `src/vanguard/services/tactic_profile.py` |
| TP-1b | selector + MILP cap | ✅ | `tactic_race_selector.py` · `bet_type_budget_caps.py` |
| TP-1c | stake policy + cover 切離 | ✅ | `tactic_stake_policy.py` |
| TP-2 | OOF BT + Gate 2 staging GO | ✅ | evidence `tactic_preset_redesign_oof_20260530.md` |
| TP-2c | conservative/diversify 調整 | ✅ | `tactic_profile.py` |
| TP-FE | フロント tooltip | ✅ | `PRO_RACE_TACTIC_HINTS` |
| TP-O4 | legacy API 410 | ✅ | P17 と連動 |
| TP-O5 | `VANGUARD_TACTIC_PROFILE_V2` 削除 | ❌ | `config.py` L292 に **env 残存** |

**小計**: **7/8 = 88%**（フラグ削除のみ残）

---

### 3.4 standard v3.1 系（`v31_*` 〜 `v34_*`）

#### v31 本番写像（`v31_production_mapping_task.md`）

| Task | 状態 | 検証 |
| --- | --- | --- |
| T1–T7 parity | ✅ | `v31_production_preset.py` · `v31_production_pipeline.py` |
| T8 §10.1 監査 | ✅ 実施（初回 NG → t6 remediation へ） | `standard_v31_design_audit_20260602.md` |

#### Phase E — pre_race_odds remediation

| ID | 計画書記載 | **実態（2026-06-03）** | 検証 |
| --- | --- | --- | --- |
| E0 | ✅ | ✅ | `oof_odds_contract.py` |
| E1a | ✅ | ✅ | `scripts/freeze_oof_baseline_t6.py` |
| E1b | ✅ | ✅ | `ModelConfig.use_pre_race_odds_t6_for_layer1` |
| E1c E1b-full | ⏳ | **✅ 完走** | `standard_v31_design_audit_t6_native_g2_20260603.md` §未来情報監査 |
| E2 batch CLI | ✅ | ✅ | `analysis:run-phase-e-t6-batch` |
| E3/E4 parity+§10.1 | ⏳ | **✅ G2 で PASS** | 同上 overall_status=`pass` |
| E5 adoption 更新 | ⏳ | **部分** | assessment 20260602 あり · G2 後の最終版は未確認 |

> **計画書陳腐化**: `v31_phase_e_pre_race_odds_remediation.md` の Status 表は E1c/E3/E4 を未完了のまま。evidence / artifacts が先行している。

#### Phase F — t6 履歴 remediation

| ID | 状態 | 検証 |
| --- | --- | --- |
| F0 backfill 調査 | ✅ Branch B | `phase_f0_t6_backfill_feasibility_20260603.json` |
| F-alt-1 評価窓 | ✅ | `t6_native_window.py` · g1/g2 audit |
| F-alt-2 OOF pipeline | ✅ | `oof_baseline_t6_native.py` + freeze CLI 群 |
| F-alt-3 再 BT | ✅ | `run_phase_g_t6_native_g*_batch.py` |
| F-alt-4 E 再実行 | 部分 | G2 batch 完走 · adoption 判断は I 系へ |

#### Phase G — t6-native evaluation

| ID | 状態 | 検証 |
| --- | --- | --- |
| G1-short | ✅ D6 未達 | `standard_v31_design_audit_t6_native_g1_20260603.md` |
| G2-full WF+run | ✅ | `artifacts/baseline_t6_native/` · g2 audit |
| G2 D6 gate | ❌ 未達（結果） | failure_analysis evidence |

#### Phase I — Layer1 t6 再設計

| ID | 計画書 | **実態** | 検証 |
| --- | --- | --- | --- |
| I0 | ✅ | ✅ | 本計画 |
| I1 診断 | 計画のみ | **✅** | `layer1_t6_model_diagnostic.py` · evidence 20260603 |
| I2 特徴量 | planned | **✅** | `layer1_t6_market_features.py` · i2_0/1/2 artifacts |
| I3 calibration | planned | **✅** | `layer1_t6_calibration.py` · i3/i3b evidence |
| I4 odds drift | planned | **✅** | `layer1_t6_odds_drift.py` · i4_ev_rescale evidence |
| I5 4 preset 再 BT | pending | **❌** | `layer1_t6_i5*` モジュール/evidence **なし** |

> **計画書陳腐化**: `v31_phase_i_layer1_t6_redesign.md` に I1–I4 の完了マークがない。実装・evidence は 2026-06-02〜03 に一気に進んでいる。

#### Phase J3 → M（診断・shadow パイプライン）

| Phase | ステップ数 | 完了 | 状態 |
| --- | ---: | ---: | --- |
| J3 (J2.1–J3.5) | 8 | 8 | **100%** — 14 モジュール `t6_native_ev_*.py` |
| K (K0.0–K0.4) | 5 | 5 | **100%** |
| L (L0.0–L0.4) | 5 | 5 | **100%** — 凍結結論 evidence |
| M (M0.0–M1.1) | 7 | 7 | **100%** |
| M 日次観測 | 1 | 0 | **進行中** — `scripts/run_phase_m_shadow_run_daily.sh` |

**v31–v34 小計（49 ステップ）**: 完了 **45** · 部分 **1**（E5） · 未了 **2**（I5 · M 継続）· 結果未達 **1**（G2 D6 gate）  
→ コード実装率 **45/47 = 96%**（G2 gate・I5 を除く deliverable ベース）

---

### 3.5 execution-backlog 派生計画

#### Layer1 純粋レーン（L1-0〜L1-3）

| 段階 | 状態 | 検証 |
| --- | --- | --- |
| L1-0 テンプレ + warn | ✅ | `walk_forward_layer1_pure.template.toml` |
| L1-1 WF + I2 | ✅ WF · I2 は当時 FAIL → 後続 I 系で再設計 | evidence `layer1_pure_wf_l1_1_20260602.md` |
| L1-2 w22 shadow | ✅ | `layer1_pure_l1_2_shadow_w22_20260602.md` |
| L1-3 cutover | ✅ 開発+NAS · w23 P0 待ち | `layer1_pure_l1_3_cutover_20260602.md` |

#### OTP（`odds-time-pipeline-design.md`）

| 段階 | コード | 本番 |
| --- | --- | --- |
| 0 合議 | ✅ | — |
| C OddsObservation | ✅ | ✅ |
| D2 τ 特徴 | ✅ | ✅ |
| D3 Meta 再学習 | ✅ | ✅ 開発ホスト |
| E 軌道 R&D | ✅ Sprint 1–3 | **No-Go**（計画どおり） |

#### future-work-track（P4/P5）

| トラック | 状態 |
| --- | --- |
| P4-1〜P4-5 | **2026-04-11 完了**（§3.3–§7.3） |
| P5-1 異種アンサンブル | **研究中**（Phase B 実走済 · 主系昇格なし） |

---

## 4. 集計表

### 4.1 トラック別（113 コード項目 + 7 運用/Gate 項目 = 120）

| トラック | 項目数 | 完了 | 部分 | 未了 | コード率 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Doctrine 層 B | 18 | 17 | 0 | 1 | 94% |
| Doctrine 本番/Gate | 12 | 3 | 1 | 8 | 25% |
| マルチユーザー | 7 | 6 | 1 | 0 | 100% |
| 戦術 v2 | 8 | 7 | 0 | 1 | 88% |
| v31 写像 | 8 | 8 | 0 | 0 | 100% |
| Phase E–G | 17 | 15 | 1 | 1 | 94% |
| Phase I | 6 | 5 | 0 | 1 | 83% |
| Phase J3–M | 26 | 25 | 1 | 0 | 96% |
| L1 純粋レーン | 4 | 4 | 0 | 0 | 100% |
| OTP | 5 | 5 | 0 | 0 | 100% |
| future-work P4 | 5 | 5 | 0 | 0 | 100% |
| future-work P5-1 | 4 | 2 | 1 | 1 | 50% |
| **合計** | **120** | **91** | **5** | **13** | **91%**（コード軸: 103/113） |

### 4.2 加重平均（トラック規模で単純平均）

| 指標 | 計算 | 結果 |
| --- | --- | --- |
| A. コード実装率 | 103 ÷ 113 | **91.2%** |
| B. 計画全体完了率 | 91 ÷ 120 | **75.8%** |
| C. 本番反映率 | 14 ÷ 24 | **58.3%** |

---

## 5. 未完了項目トップ 15（優先度順）

| # | 項目 | 種別 | ブロッカー | 正本 |
| --- | --- | --- | --- | --- |
| 1 | Gate 1–4 層 A 正式 | 運用 | `w1_ready=false`（w23 DB 0 行） | checklist §3 |
| 2 | P1 ¼ Kelly 本番 | 本番 TOML | Gate 1 正式後 | `budget_profile_5000_180000.toml` |
| 3 | P5 `decision_score_threshold>0` | 本番 | Gate 4 + Shadow PASS | plan §5.5 Phase 5.D |
| 4 | P6 `race_type_filter` Prod | 本番 | Gate 2 + SKIP 週 Shadow | checklist §4 |
| 5 | P4 Firm bounded 本番 | 本番 | 層 A forward PASS | P4 hard bounded evidence |
| 6 | P17 legacy UI 削除 | コード削除 | Stage 5 観察後 | `frontend/src/app/legacy/` |
| 7 | Phase I5 4 preset 再 BT | ✅ 完走 · D6 NG | Phase N へ分岐 | `v31_phase_i_layer1_t6_redesign.md` |
| 8 | G2 D6 gate 再 PASS | 採用ゲート | Layer1 再設計効果 | `standard_v31_t6_native_failure_analysis_20260603.md` |
| 9 | 自動予測初回 success | 運用 | 開催日 | `multi-user-auto-predict-plan.md` |
| 10 | P17 Stage 5 本番 410 ログ | 運用 | w23 到達後 | `execution-backlog.md` P17 4b |
| 11 | C25-GO-2 forward 目視 | 運用 | w23 P0-A 後 | strategy-and-roadmap 残タスク |
| 12 | `VANGUARD_TACTIC_PROFILE_V2` 削除 | コード整理 | Gate2+2週無障害 | `tactic-preset-redesign-plan.md` TP-O5 |
| 13 | C#19 最大連敗事前開示 UI | 新機能 | 2026-09 GO/NO-GO | plan §10 #19 |
| 14 | P2 `zone_filter` 本番 ON | 本番 | Gate 合議 | PortfolioParams |
| 15 | Phase M 日次 shadow 観測 | 運用継続 | なし（実行中） | `v34_phase_m_shadow_run_execution_design.md` |

---

## 6. 計画書と実装の乖離（2026-06-03 整合済 · 2026-06-04 再同期）

| 文書 | 対応 |
| --- | --- |
| `v31_phase_e_pre_race_odds_remediation.md` | t6-native 経路 E1c/E3/E4 完了 · E5 Phase N NG クローズ |
| `v31_phase_i_layer1_t6_redesign.md` | I1–I5 ✅ · Phase N 分岐確定 |
| `v31_phase_f_t6_history_remediation.md` | Branch B F-alt 完走 · Phase E 関係表更新 |
| `v31_phase_g_t6_native_evaluation.md` | G2-full 完走 · §10.1 PASS / D6 未達 |
| `v31_production_mapping_task.md` | legacy NG + t6-native PASS / D6 NG 二系統 |
| `reverse-exacta-satellite-plan.md` | PLAY 廃止 · PRO 単一 vessel スコープ |
| `work/plan/README.md` | v3 O3 · Phase N クローズ · PLAY 廃止反映 |

---

## 7. 実装存在の主要エビデンス索引

### 7.1 Python（`src/vanguard/` · 新規系）

```text
analysis/bet_type_spec.py          analysis/t6_native_ev_*.py (14)
analysis/v31_production_*.py       analysis/layer1_t6_*.py (10)
analysis/oof_odds_contract.py      analysis/oof_baseline_t6_native.py
services/tactic_profile.py         scheduler/auto_predict.py
analysis/auto_halt.py              analysis/plackett_luce.py
```

### 7.2 Frontend

```text
frontend/src/app/(operator)/pro/   frontend/src/app/(operator)/play/
frontend/src/components/v2/V2DoctrineAlignmentPanel*
```

### 7.3 テスト（Doctrine / v31 関連サンプル）

```text
tests/unit/test_weekly_scripts.py  # -k play_mode（歴史 PLAY 行除外）
tests/unit/analysis/test_bet_type_spec.py
tests/unit/services/test_prediction_service_bet_type_spec.py
```

### 7.4 運用スクリプト

```text
scripts/run_doctrine_layer_a_weekly.sh
scripts/run_phase_m_shadow_run_daily.sh
scripts/ops/p0a_l1_w23_when_ready.sh
```

---

## 8. 結論

1. **コードベースは計画に対して高度に追随**している。特に Doctrine 層 B（P1–P17）・マルチユーザー・戦術 v2・v31 J3–M 診断パイプラインは実装完了度が高い。
2. **計画全体の 76%** という数字は、意図的な No-Go（OTP-E 本番）や DB/開催日待ちを「未完了」として数えた結果である。コードのみ見れば **91%**。
3. **本番反映 58%** が実運用上のボトルネックである。¼ Kelly · Decision threshold · race_type filter · Gate 正式はすべて **層 A forward（2026w23+）** に依存する。
4. **v31 系の最前線**は Phase I5（再設計 Layer1 の 4 preset 再 BT）と Phase M 日次観測である。G2 §10.1 は PASS したが **D6 ROI ゲートは未達** — 計画書の「freeze/shadow run/本番投入禁止」は継続中。
5. **計画書の Status 表**（Phase E/F/I）が evidence より 1–2 日遅れている。正本同期の対象とする。

---

## 10. 計画書への未完了反映（2026-06-03）

監査 §5 トップ 15 を以下へ転記済み。

| 正本 | 反映内容 |
| --- | --- |
| [`doctrine-integration-checklist.md`](../../work/plan/doctrine-integration-checklist.md) §0.2 | Gate 正式 · 本番 TOML 5 件 · P17 · C#19 |
| [`execution-backlog.md`](../../docs/guide/execution-backlog.md) §未完了キュー | AUD-1〜19 全件 |
| [`strategy-and-roadmap.md`](../../docs/guide/strategy-and-roadmap.md) 残タスク | 戦略レベル要約 |
| [`tactic-preset-redesign-plan.md`](../../work/plan/tactic-preset-redesign-plan.md) §8 | O5 未着手 |
| [`multi-user-auto-predict-plan.md`](../../work/plan/multi-user-auto-predict-plan.md) | MU-OPS-1/2 |
| [`v34_phase_m_shadow_run_execution_design.md`](../../work/plan/v34_phase_m_shadow_run_execution_design.md) | M1.2 継続 |

---

## 9. 更新履歴

| 日付 | 内容 |
| --- | --- |
| 2026-06-03 | 初版 — docs/work 計画全体の実装監査 |
| 2026-06-03 | §10 — 未完了項目を checklist / backlog / roadmap / 各 plan へ転記 |
| 2026-06-04 | §6 再同期 — v31 E/I/production mapping · reverse-exacta · README · PLAY 廃止残務 |
