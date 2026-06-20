# Stage1 L4 能力再構築レーン — 計画 — 2026-06-15

Status: **closed** — Phase 0〜2 · L4-WF/L3 **完走**（2026-06-18）· 後続は [`stage1_standard_psych_v1_adoption_plan_20260618.md`](stage1_standard_psych_v1_adoption_plan_20260618.md)  
Related: [`stage1_deploy_remediation_next_plan_20260614.md`](stage1_deploy_remediation_next_plan_20260614.md) · [`layer1-decision-layer-spec.md`](../../spec/layer1-decision-layer-spec.md) · [`stage1_l4_wf_tier_s_pursuit_plan_20260617.md`](stage1_l4_wf_tier_s_pursuit_plan_20260617.md)

**本番 TOML 自動反映禁止** — 是正探索レーン（exploration_lane_closed）の **上書きではない** 新レーンである。

---

## 要点

- **この文書の目的**: Stage1 L4 能力再構築（Phase 0〜2 · L4-WF/L3）の完走記録である。
- **読者が取る判断**: **能動レーンは closed** — Tier S レベル 1〜3 は tier_s 0 · 次は psych_v1 → レベル 4。
- **いま関係あること**: Phase 0〜2 **完走** · L4-L3 **レーンクローズ** · **PSY-V1 closed** · **preset trial active**（2026-06-20 以降）。

---

## 0. 背景とギャップ

| 枠         | FPA009 全体 | 2025 通年 | 是正レーン best（参考）                         |
| ---------- | ----------: | --------: | ----------------------------------------------- |
| 標準(堅実) |       93.8% |     83.1% | PG-9 #7 **101.9%**（shadow Tier C · G-YEAR ❌） |
| 利益最大   |       91.1% |     86.0% | joint #24 **101.6%**（shadow Tier C）           |
| 別券種     |       92.5% |     77.1% | PG-7 #17 **84.8%**（G-CORR ✅ · ROI ❌）        |

是正レーンは **固定 OOF + MILP/ゲート** に限定され、L3 診断の EV1.25+ 2025 **70%** は未解決である。

---

## 1. レーン構成

```mermaid
flowchart LR
  P0[Phase 0 診断]
  P1[Phase 1 能力 L1-L4]
  P2[Phase 2 執行 L5-L6]
  P0 --> P1 --> P2
  P2 --> FPA[FPA0xx 監査]
```

| Phase | 内容                                                      | 状態                    |
| ----- | --------------------------------------------------------- | ----------------------- |
| **0** | 3 枠失敗分解 · L3 診断 · Decision パイロット              | **2026-06-15 完走**     |
| **1** | 特徴量仮説検証 · シフト対応 WF · 枠別校正 · Decision 配線 | **2026-06-15 完走**     |
| **2** | MILP 再設計（PG-9 型）· ゲート仕上げ                      | **2026-06-15 合議可決** |

---

## 2. Phase 0 Done 条件

| ID   | 成果物                                                | Done                        |
| ---- | ----------------------------------------------------- | --------------------------- |
| P0-1 | `stage1_l4_phase0_preset_failure_dissection_20260615` | 3 枠 × 2025通年/Q3/YTD/全体 |
| P0-2 | `stage1_deploy_l3_period_diagnostics.json` 更新       | v3 OOF 起点で再生成         |
| P0-3 | `stage1_l4_decision_pilot_20260615`                   | v0_2 学習 + テスト ROI 参考 |
| P0-4 | shadow pilot round 3                                  | 再現 ±0.5pp                 |

---

## 3. 特徴量仮説リスト（Phase 1 候補 · 10 本以内）

Layer1 純粋レーン（`banned_feature_columns.json` 遵守）内の優先候補である。

| #   | 仮説                                 | 狙い                 | 検証                   |
| --- | ------------------------------------ | -------------------- | ---------------------- |
| H1  | 休養間隔・連闘負荷の再定義           | 2025 Q3 悪化月       | 1 列アブレーション     |
| H2  | コース適性（距離・馬場差）の交互作用 | 標準 馬単赤字        | 交互作用列追加         |
| H3  | 騎手×厩舎×条件の組み合わせ           | 全枠 2025 通年       | カテゴリ集約           |
| H4  | 構造化コメント派生（未載列）         | deploy 70 列との差分 | 棚卸し + 単列追加      |
| H5  | 前走タイム・上がり偏差（PiT 単調）   | L3 EV 過大           | WF + 2025 スライス     |
| H6  | 枠別 isotonic 校正（L3）             | 予測過大 4.5pt       | 3 校正器 · 4961 窓     |
| H7  | レース内正規化 + オッズ帯別スケール  | 高 EV 帯 ROI         | L3 サブレーン          |
| H8  | Decision v0_2 全枠配線               | 市場歪みの選別       | 枠別 Decision 学習     |
| H9  | 別券種専用教師（複勝・三連複）       | G-CORR + ROI         | 標準勝率モデルから分離 |
| H10 | 2025 レジーム検知（月次ドリフト）    | FPA011 再発防止      | 入力分布監査 JSON      |

---

## 4. WF 再学習設計（FPA011 との差分）

| 項目       | FPA011（不採用）          | L4 設計                                       |
| ---------- | ------------------------- | --------------------------------------------- |
| 学習窓     | pre-2025 単一窓           | **WF fold · 2025 を検証に含む**               |
| モデル列数 | 59 列（再スコア失敗 868） | **本番 70 列と整合** · 再スコア成功率ゲート   |
| 採用条件   | 全体 ROI のみ             | **2025 通年非劣化** 必須 + 全体改善           |
| 校正       | 共通 v3                   | **枠別 or 年次** を Phase 1 で A/B            |
| 執行       | 未分離                    | **L3/L4 改善後** に MILP 再監査               |
| 工数見積   | ~3.5h（単窓）             | Phase 1 合議後に `retrain-cost-estimate` 更新 |

**ゲート（Phase 1 出口）**

1. deploy 再スコア失敗率 **0%**（4961 窓）
2. 2025 通年 ROI ≥ FPA009 比 **+3pt** 以上（いずれか 1 枠）または 3 枠平均非劣化
3. 2026 YTD **-5pt 以内**（悪化上限）

---

## 5. 制約（継承）

| 項目                 | 内容                                 |
| -------------------- | ------------------------------------ |
| 監査窓               | 4961 レース · 2025-01-01〜2026-06-07 |
| 本番 TOML            | 自動反映 **禁止**                    |
| MILP focus Optuna    | v5+ **同型禁止**                     |
| ticket_gates MILP 前 | **禁止**                             |
| Layer1               | 市場代理列 **禁止**（spec §2.2）     |

---

## 6. 再現

```bash
uv run task analysis:stage1-l4-phase0-preset-failure-dissection
uv run task analysis:stage1-deploy-model-diagnostics
uv run task analysis:stage1-l4-decision-pilot
uv run task analysis:stage1-l4-phase1-capability
```

Phase 2 計画: [`stage1_l4_phase2_milp_redesign_plan_20260615.md`](stage1_l4_phase2_milp_redesign_plan_20260615.md)

```bash
# Phase 2 ベースライン再現（着手前）
uv run task analysis:fpa014-deploy-pg9-standard-redesign-audit
uv run task analysis:fpa013-deploy-combined-remediation-audit -- --gate-source joint --joint-gates-trial 24
```

---

## 7. 変更履歴

| 日付       | 内容                                                                                                                                   |
| ---------- | -------------------------------------------------------------------------------------------------------------------------------------- |
| 2026-06-15 | Phase 2 MILP 再設計 · 合議可決 · phase2 plan / council evidence                                                                        |
| 2026-06-18 | **closed** — L4-WF/L3 完走 · psych_v1 レーンへ — [横断同期](../evidence/doc_cross_sync_post_l4_tier_s_pause_psych_v1_lane_20260618.md) |
