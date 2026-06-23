# AT-03 ③ 独立 — 別券種補完再探索 — 2026-06-21

Status: **closed** — WP-0〜3 ✅ · WP-5 合議 ✅ · 生存 0 · 別券種差替見送り  
Related: [COMP-P1（closed）](./stage1_post_standard_complementary_preset_discovery_plan_20260621.md) · [COMP-P1 合議](../evidence/stage1_comp_p1_council_minutes_20260621.md) · [COMP-P2 合議](../evidence/stage1_comp_p2_council_minutes_20260622.md) · [COMP-P2 closure](../evidence/stage1_comp_p2_lane_closure_20260622.md) · [4961 監査](../../review/20260621_standard_preset_candidate_comparison_4961/review.md) · [守備ゼロベース設計](../evidence/phase_t_u4_defensive_zerobase_design_20260610.md) · [`development-posture.md`](../../guide/development-posture.md) §5.5

**本番 TOML 自動反映禁止** · **本番 UI 差替は WP-5 合議可決後のみ**（COMP-P1 可決：3 枠維持 · 差替見送りを継承）

---

## 要点

- **この文書の目的**: COMP-P1 で **AT-03（別券種）** が PG-8 ② のみでは **標準と独立できなかった** ため、**③ 券種身分 · 選抜器 · Delta 型** を列挙し直し、**③ 固定 → ② Optuna → 生存ゲート → 合議** で **別券種枠の後継候補** を探す。
- **読者が取る判断**: COMP-P1 と同型の **機械ゲート** を正本とする。成功の第一条件は **vs 標準 Jaccard ≤ 0.40**（G-SURV-5）である。
- **スコープ外**: 利益最大（focus / AT-05）· 標準 · AT-01/02 — **本レーンは別券種（defensive / AT-03）のみ**。

---

## 0. レーン ID · スコープ

| 項目         | 値                                                                           |
| ------------ | ---------------------------------------------------------------------------- |
| レーン ID    | **COMP-P2**（Complementary Preset · AT-03 layer-3 independent）              |
| 親レーン     | COMP-P1 **closed** — 生存 0 · 3 枠維持                                       |
| 固定スロット | **標準** — `standard_aggressive_u0_v1` · **再探索禁止**                      |
| 可変スロット | **0〜1**（本レーンの生存代表が **1** 件以上のときのみ · 別券種 UI 差替候補） |
| UI 対象      | **`pro_race_tactic=defensive`（別券種）** のみ — focus / 標準は触らない      |
| 成果物       | ③ manifest · Optuna JSON · survival JSON · （任意）review · 合議議事録       |

---

## 1. 背景（COMP-P1 からの引き継ぎ）

### 1.1 COMP-P1 AT-03 最良 trial（trial 2 · 候補窓 Optuna）

| 窓             | 購入率 | ROI%  | vs 標準 Jaccard | 月次相関  |
| -------------- | ------ | ----- | --------------- | --------- |
| 4961 全窓      | 5.0%   | 248.2 | **0.88**        | **0.999** |
| ホールドアウト | 5.1%   | 112.3 | —               | —         |

**脱落**: G-SURV-2（参戦帯 10–14%）· G-SURV-5/6（独立枠）· ホールドアウト G-SURV-1（130% 未達）。

### 1.2 診断

| 仮説     | 根拠                                                                                                                                                                                           |
| -------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| ② 飽和   | PG-8 3 レバー（`min_expected_return_index` · `max_tickets_total` · `min_odds_wide`）だけでは参戦帯未達                                                                                         |
| ③ 未分離 | `def_s2_wide_exclude` + participation alignment が **標準 remediation 経路と同型** に近い                                                                                                      |
| 既存資産 | [PG-7 decouple](../../src/vanguard/analysis/stage1_deploy_defensive_decouple_optuna.py) · [守備候補 9 系](../evidence/phase_t_u4_defensive_zerobase_design_20260610.md) · PG-L4-7c 別券種 MILP |

**本 plan の変更点**: COMP-P1 AT-03 は **③=def_s2 固定 + ② PG-8** だった。**COMP-P2 は ③ を複数列挙** し、各 ③ 内で ② のみ Optuna する。

---

## 2. 設計原則

| 層    | COMP-P2 での扱い                                                                             |
| ----- | -------------------------------------------------------------------------------------------- |
| **③** | **DEF-03-A〜G** として **事前列挙 · 固定** — trial 間で ③ を混ぜない                         |
| **②** | ③ ごとに Optuna（PG-8 型 **または** PG-7 decouple 型 — ③ に紐づく探索空間のみ）              |
| **—** | 評価契約 **COMP-P1 と同一** — `u4_production_lineup_audit` · v2c OOF · 4961 + ホールドアウト |

**探索禁止**

- `free_bet_types` 横断 Optuna（Doctrine #19）
- 標準 · focus スロットへの書込
- COMP-P2 実行中の `apply_standard_production_preset()` 変更
- 結果確認後の閾値再探索

---

## 3. ③ バリアント候補（機械列挙 · WP-0 正本）

名称は **仮 ID**（UI 日本語名は WP-5）。実装シードは既存モジュールを **写すのみ** — 新規 doctrine 追加は WP-1 以降。

| ID       | ③ 概要                       | 実装シード（参考）                                                | 参戦帯目安 | 独立化の狙い                    |
| -------- | ---------------------------- | ----------------------------------------------------------------- | ---------- | ------------------------------- |
| DEF-03-A | COMP-P1 再現（ベースライン） | `def_s2_wide_exclude` · PG-8 participation                        | 10–14%     | COMP-P1 比較用 · **採用期待低** |
| DEF-03-B | PG-7 · orthogonal_profile    | `DeployDefensiveDecoupleKnobs` · `wide_policy=orthogonal_profile` | 10–14%     | 券種 mix 直交 · PG-7 正本       |
| DEF-03-C | PG-7 · wide_only_post        | decouple · `wide_only_post`                                       | 10–14%     | ワイド中心 · 単勝直交           |
| DEF-03-D | 超疎通 greedy                | `def_s3_ultra_sparse`                                             | 8–12%      | 点数抑制 · 標準とレース集合分離 |
| DEF-03-E | 的中安定目的                 | `def_s4_hit_stable`                                               | 10–14%     | or_hit 重み · 券種 mix 変更     |
| DEF-03-F | greedy + 高利益ゲート        | `def_s5_greedy_tight`                                             | 8–12%      | greedy · 参戦レース選別         |
| DEF-03-G | EV 厳格 + 点数抑制           | `def_s1_ev_strict`                                                | 8–12%      | 高 ERI · 低点数                 |

**WP-0 出力**: `artifacts/monitoring/comp_p2/comp_p2_def03_layer3_manifest.json`  
**列挙根拠**: [`build_defensive_candidates()`](../../src/vanguard/analysis/phase_t_u4_defensive_zerobase_design.py) · [`defensive_decouple_knobs_from_trial`](../../src/vanguard/analysis/stage1_deploy_defensive_decouple_optuna.py)

---

## 4. ② Optuna（③ バリアント単位）

| 項目       | 正本                                                                                        |
| ---------- | ------------------------------------------------------------------------------------------- |
| 評価契約   | **`u4_production_lineup_audit` · v2c OOF** — COMP-P1 と同一                                 |
| 窓         | 候補生成 **2025-01-01〜2025-08-31** · ホールドアウト **2025-09-01〜2026-02-28** · 4961 全窓 |
| 目的関数   | 合議 **D** — ROI ≥ **130%** の中で `utility = PR × (ROI − 100)` 最大                        |
| trials / ③ | **40**（COMP-P1 と同量级）                                                                  |
| 並列       | DEF-03-\* **独立 job**                                                                      |

### 4.1 ② 探索空間（③ 別）

| ③ 群         | ② レバー（例）                                                                                                             |
| ------------ | -------------------------------------------------------------------------------------------------------------------------- |
| DEF-03-A     | PG-8: `min_expected_return_index` · `max_tickets_total` · `min_odds_wide`（COMP-P1 再現）                                  |
| DEF-03-B · C | PG-7 decouple 部分空間: `def_min_expected_return_index` · `def_min_odds_wide` · `def_or_hit_weight` · race/portfolio gates |
| DEF-03-D〜G  | ③ 固定 params 上の PG-8 参戦ノブ **または** 静的評価 + 軽量 ②（manifest で固定）                                           |

**task 名（予定）**

- `analysis:stage1-comp-p2-def03-manifest`
- `analysis:stage1-comp-p2-def03-shadow-optuna`
- `analysis:stage1-comp-p2-def03-survival-screen`

---

## 5. 生存ゲート（COMP-P1 §5.1 継承）

| ID       | 条件                                      | COMP-P2 追加メモ                                                                                                         |
| -------- | ----------------------------------------- | ------------------------------------------------------------------------------------------------------------------------ |
| G-SURV-1 | 全窓 + **ホールドアウト** ROI ≥ **130%**  | ホールドアウト未達 → **reject**（U4 守備設計同型）                                                                       |
| G-SURV-2 | 購入率 ∈ **10–14%** ±2pt                  | `defensive` · [`PRESET_PR_REFERENCE_BANDS`](../../src/vanguard/analysis/stage1_deploy_preset_participation_alignment.py) |
| G-SURV-3 | 月次黒字ブロック ≥ **2**（4961 内）       | —                                                                                                                        |
| G-SURV-4 | n_bets ≥ **100**（4961 全窓）             | —                                                                                                                        |
| G-SURV-5 | vs **標準（U0 積極）** Jaccard ≤ **0.40** | **COMP-P2 最重要** — COMP-P1 AT-03 は 0.88 で脱落                                                                        |
| G-SURV-6 | vs 標準 月次収益相関 ≤ **0.40**（n≥10）   | COMP-P1 AT-03 は 0.999 で脱落                                                                                            |

**採用判定**: 上記 **すべて** + ③ バリアント代表 **1 件以上**。0 件なら **別券種差替見送り** を WP-5 で可決。

---

## 6. ワークパッケージ

| WP   | 内容                                     | 出力                                                                | Done               |
| ---- | ---------------------------------------- | ------------------------------------------------------------------- | ------------------ |
| WP-0 | DEF-03-A〜G ③ manifest · 評価契約        | `artifacts/monitoring/comp_p2/comp_p2_def03_layer3_manifest.json`   | ✅                 |
| WP-1 | 各 ③ 40 trial Shadow Optuna              | `comp_p2_def03_optuna/{def03_id}.json`                              | ✅                 |
| WP-2 | 4961 + ホールドアウト生存スクリーン      | `comp_p2_def03_survival_screen.json`                                | ✅                 |
| WP-3 | 生存 ③ 間クラスタ · 代表 1 件選定        | `comp_p2_def03_adoption_proposal.json`                              | ✅                 |
| WP-4 | 4961 横並び性能監査（代表のみ · 生存時） | `docs/review/YYYYMMDD_comp_p2_def03_survivor/`                      | —（生存 0 · 省略） |
| WP-5 | **合議** — 別券種差替可否 · UI 名称      | `docs/analysis/evidence/stage1_comp_p2_council_minutes_20260622.md` | ✅                 |
| WP-6 | （任意）defensive 実装 · UI 反映 PR      | 合議可決後 · **別 PR** · TOML 自動反映 **禁止**                     | —（否決）          |

**WP-1〜2**: ops-safety — 長時間 BT · **plan 起票 = 研究レーン可決の起票**。本番実行前に batch minutes へ COMP-P2 行を追記すること。

**コード再利用**: [`stage1_comp_p1_*`](../../src/vanguard/analysis/) を **COMP-P2 用に fork/拡張**（③ manifest · eval · optuna · survival）。WP-0 と WP-1 は **同一 PR 可**。

---

## 7. 命名（WP-5 のみ）

| ルール | 内容                                                                    |
| ------ | ----------------------------------------------------------------------- |
| 前提   | G-SURV-5/6 **通過** 代表が **≥1**                                       |
| UI     | 表示名 **「別券種」維持** を第一候補 · `pro_race_tactic=defensive` 不変 |
| 禁止   | Optuna trial 番号の UI 露出                                             |

---

## 8. Done 条件（COMP-P2 closed）

| #   | 条件                                                            | 判定                                                                     |
| --- | --------------------------------------------------------------- | ------------------------------------------------------------------------ |
| 1   | WP-0 manifest が Doctrine ②③ と突合済み                         | ✅                                                                       |
| 2   | DEF-03-A〜G の Optuna + 生存スクリーン完走                      | ✅                                                                       |
| 3   | ホールドアウト通過代表 **≥1** または **0** を evidence で明示   | ✅（0 · [closure](../evidence/stage1_comp_p2_lane_closure_20260622.md)） |
| 4   | vs 標準 Jaccard 表 · utility 表が review または evidence に掲載 | ✅（[合議](../evidence/stage1_comp_p2_council_minutes_20260622.md) §2）  |
| 5   | WP-5 合議で **別券種差替可否** が可決                           | ✅                                                                       |
| 6   | `development-posture.md` §5.5 · `execution-backlog.md` を同期   | ✅                                                                       |

---

## 9. リスク · 中止条件

| リスク                                  | 対策                                                           |
| --------------------------------------- | -------------------------------------------------------------- |
| 全 ③ で G-SURV-5 未達                   | **記録のみ** — COMP-P1 と同様 · 別券種差替見送りを WP-5 提案   |
| 独立は達成するが ROI ホールドアウト未達 | def_s2 系と同型 — ③ 追加列挙は **plan 改訂** で検討            |
| PG-7 decouple 実装コスト                | WP-0 で eval_mode を manifest 固定 · COMP-P1 eval を最大再利用 |
| 多重比較                                | 7 ③ × 40 trials を evidence 冒頭に開示                         |

---

## 10. 関連コマンド（参考 · WP 実装後）

```bash
uv run task analysis:stage1-comp-p2-def03-manifest
uv run task analysis:stage1-comp-p2-def03-shadow-optuna
uv run task analysis:stage1-comp-p2-def03-survival-screen
uv run task analysis:stage1-comp-p2-def03-adoption-proposal
```

---

## 11. 更新履歴

| 日付       | 内容                                                                                                |
| ---------- | --------------------------------------------------------------------------------------------------- |
| 2026-06-22 | WP-1〜3 完走 · 生存 0 · [合議](../evidence/stage1_comp_p2_council_minutes_20260622.md) · **closed** |
