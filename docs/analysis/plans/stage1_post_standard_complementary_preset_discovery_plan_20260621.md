# 標準固定後 — 補完プリセット探索レーン — 2026-06-21

Status: **closed** — WP-0〜3 ✅ · WP-5 合議 2026-06-21 — [minutes](../evidence/stage1_comp_p1_council_minutes_20260621.md) · 生存 **0** · 本番 3 枠 **差替なし**  
Related: [4961 監査](../../review/20260621_standard_preset_candidate_comparison_4961/review.md) · [preset 設計 plan（closed）](./stage1_preset_design_and_execution_layers_20260620.md) · [合議 2026-06-20](../evidence/stage1_preset_design_council_minutes_20260620.md) · [`tactic_profile.py`](../../src/vanguard/services/tactic_profile.py) · [`development-posture.md`](../../guide/development-posture.md) §5.5

**本番 TOML 自動反映禁止** · **本番 UI 3 枠の即時差替禁止**（生存判定 + 合議後のみ）

---

## 要点

- **この文書の目的**: 標準を **U0 積極**（`standard_aggressive_u0_v1`）に固定したうえで、**残り枠を Optuna 主導でゼロから見つける**のではなく、**③ アーキタイプ候補 → ② Optuna → 生存ゲート → クラスタ → 合議命名** の順で補完プリセットを再設計する。
- **読者が取る判断**: Doctrine #19 に従い **プリセット全体を Optuna の自由次元にしない**。探索は **枠ごと** · **③ 固定** · **評価契約は Shadow BT と同一**。
- **いま関係あること**: 本番 **利益最大** / **別券種** は旧 L4 正本のまま。**個数・表示名は本 plan 完了まで凍結**（試験 `trial_presets` は月次保守のみ）。

---

## 0. レーン ID · スコープ

| 項目         | 値                                                                          |
| ------------ | --------------------------------------------------------------------------- |
| レーン ID    | **COMP-P1**（Complementary Preset discovery post-standard）                 |
| 固定スロット | **標準** — `apply_standard_production_preset()` · 本レーンで **再探索禁止** |
| 可変スロット | **0〜3**（生存クラスタ数 − 1）。上限 **本線 3 枠（標準含む）**              |
| 成果物       | evidence JSON/MD · 生存 trial 表 · 合議議事録 · （任意）manifest 草案       |

---

## 1. 背景

| 経緯            | 内容                                                                                                                                                                           |
| --------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| 標準正本化      | 4961 窓 BT で **U0 積極** が折衷目標 D を満たす — [`standard_preset_candidate_comparison_audit.py`](../../src/vanguard/analysis/standard_preset_candidate_comparison_audit.py) |
| 旧標準・PG-9    | 4961 上 **実用不可**（参戦 ~0%）                                                                                                                                               |
| 本番 UI         | **標準 / 利益最大 / 別券種** — 後者 2 枠は **旧 focus / defensive 実装**（PG-L4-2 / PG-7 系）                                                                                  |
| 2026-06-20 教訓 | `free_bet_types` 横断 Optuna は Shadow BT で **同一買い目に収束** — [PR-ROI pipeline](../evidence/stage1_pr_roi_balance_pipeline_20260620.md)                                  |
| Doctrine        | 戦術プリセットは **制約条件のセット** — Optuna 自由次元にしない（[`optimization-design.md`](../../spec/optimization-design.md) §10 · 合議 #19）                                |

**問題設定**: 個数・役割を先に固定しない探索は **研究としては有効** だが、**ROI 単独 Optuna** では独立枠が生まれない。本 plan は **探索 → 機械的生存 → 人間が個数・名称を確定** に分離する。

---

## 2. 設計原則（②③ · 2026-06-20 合議継承）

| 層    | 内容                           | 本レーンでの扱い                                        |
| ----- | ------------------------------ | ------------------------------------------------------- |
| **③** | 券種身分 · 選抜器 · Delta 型   | **アーキタイプごとに固定** — Optuna で横断しない        |
| **②** | ERI/EV · 点数 · psych · ゲート | **アーキタイプ内のみ Optuna**                           |
| **—** | OOF · 校正 · BT 契約           | **全 trial 共通**（`u4_production_lineup_audit` · v2c） |

**探索禁止（全アーキタイプ）**

- `free_bet_types` · `doctrine_mode` 横断 · 標準スロットへの書込
- 本 plan 実行中の **`apply_standard_production_preset()` 変更**
- 結果確認後の閾値・knob 再探索（性能監査 `post_result_config_change_forbidden`）

---

## 3. ③ アーキタイプ候補（シード · 固定表）

Optuna 前に **機械列挙** する。名称は **仮 ID のみ**（UI 日本語名は §7）。

| ID    | ③ 概要                      | 実装シード（参考）                     | 参戦帯目安（探索前） | 4961 素材          |
| ----- | --------------------------- | -------------------------------------- | -------------------- | ------------------ |
| AT-01 | U0 勝負 · MILP 利益最大化   | `gamble_v1` · `pro_race_tactic=gamble` | 7〜12%               | ROI 105% · 独立    |
| AT-02 | 厳選 · 低参戦               | `conservative_v1` · trial `steady`     | 6〜8%                | 参戦 ~0% · 要②調整 |
| AT-03 | ワイド · 複勝直交           | `def_s2_wide_exclude` · `defensive`    | 10〜14%              | 旧別券種           |
| AT-04 | L4 参戦 hybrid              | trial `l4_participation`               | 10〜14%              | P1 Jaccard 0.44%   |
| AT-05 | 単勝 · 馬単中心（focus 系） | `focus` · PG-L4-2 正本                 | 20〜32%              | L4 focus MILP      |
| AT-06 | v3.1 D6 均衡（参照）        | `standard_v31_balanced`                | —                    | 4961 ベースライン  |

**WP-0**: 上表を `ExperimentPresetRunSpec` 相当の **frozen archetype manifest** に落とす（JSON 正本 · コード変更は WP-1 と同 PR 可）。

---

## 4. ② Optuna（アーキタイプ単位）

| 項目                  | 正本                                                                                                              |
| --------------------- | ----------------------------------------------------------------------------------------------------------------- |
| 評価契約              | **`u4_production_lineup_audit` · v2c OOF** — Shadow BT と同一                                                     |
| 窓                    | **4961**（2025-01-01〜2026-06-07）+ **ホールドアウト**（§5.3）                                                    |
| レバー（例）          | PG-8 型: `min_eri_delta` · `ev_threshold_relief` · `max_tickets_total` · `gate_min_ticket_count` · psych 参戦ノブ |
| 目的関数              | 合議 **D** 継承: ROI ≥ **130%** の中で `utility = PR × (ROI − 100)` 最大                                          |
| trials / アーキタイプ | **40**（PG-8 shadow Optuna と同量级 · 合議で増減可）                                                              |
| 並列                  | アーキタイプ **独立 job** — 相互の knob を混ぜない                                                                |

**task 名**: `analysis:stage1-comp-p1-archetype-shadow-optuna` · `analysis:stage1-comp-p1-archetype-manifest`

---

## 5. 生存ゲート（機械 · 採用前）

### 5.1 単 trial ゲート

| ID       | 条件                                             | 根拠                                                                                                            |
| -------- | ------------------------------------------------ | --------------------------------------------------------------------------------------------------------------- |
| G-SURV-1 | 全窓 ROI ≥ **130%**                              | 合議 D                                                                                                          |
| G-SURV-2 | 購入率 ∈ アーキタイプ **参戦帯目安 ±2pt**        | [`PRESET_PR_REFERENCE_BANDS`](../../src/vanguard/analysis/stage1_deploy_preset_participation_alignment.py) 拡張 |
| G-SURV-3 | 月次ブロック ≥ **2**（4961 内）                  | 一撃依存排除                                                                                                    |
| G-SURV-4 | n_bets ≥ **100**（全窓）                         | 4961 上の統計安定                                                                                               |
| G-SURV-5 | vs **標準（U0 積極）** ticket Jaccard ≤ **0.40** | G-CORR · 独立枠                                                                                                 |
| G-SURV-6 | vs **標準** 月次収益相関 ≤ **0.40**（n≥10）      | 4961 監査 §16 系                                                                                                |

### 5.2 ホールドアウト（必須）

| 区分              | 期間                   |
| ----------------- | ---------------------- |
| 候補生成 · Optuna | 2025-01-01〜2025-08-31 |
| ホールドアウト    | 2025-09-01〜2026-02-28 |

- ホールドアウトで **G-SURV-1 未達** → その trial は **reject**（U4 defensive 設計と同型）

### 5.3 クラスタリング · 個数決定

1. 生存 trial の **購入 ticket 集合** で Jaccard 距離行列
2. **完全連結 · 閾値 0.35** でクラスタ（調整可 · evidence に記録）
3. クラスタごとに **utility 最大 trial を代表**
4. **代表クラスタ数 K′**:
   - K′ = 0 → **本線 1 枠（標準のみ）** を合議提案
   - K′ = 1 → 本線 **2 枠**（標準 + 1）
   - K′ ≥ 2 → 本線 **3 枠**（標準 + 上位 2 代表）— **上限 3**
5. 第 2 代表以降は **相互 Jaccard ≤ 0.40** を必須

**Optuna は K を決めない** — 上記が **個数決定の正本**。

---

## 6. ワークパッケージ

| WP   | 内容                                     | 出力                                                                | Done                       |
| ---- | ---------------------------------------- | ------------------------------------------------------------------- | -------------------------- |
| WP-0 | アーキタイプ manifest · 評価契約固定     | `artifacts/monitoring/comp_p1/comp_p1_archetype_manifest.json`      | ✅                         |
| WP-1 | AT-01〜05 各 40 trial Shadow Optuna      | `comp_p1_archetype_optuna/{archetype_id}.json`                      | ✅                         |
| WP-2 | 4961 全窓 + ホールドアウト再評価         | `comp_p1_survival_screen.json`                                      | ✅                         |
| WP-3 | クラスタ · 代表 trial · K′ 提案          | `comp_p1_cluster_proposal.json`                                     | ✅                         |
| WP-4 | 4961 横並び性能監査（代表のみ）          | `docs/review/YYYYMMDD_comp_p1_survivors/`                           | —（生存 0 · 省略）         |
| WP-5 | **合議** — 個数 · UI 名称 · API key 対応 | `docs/analysis/evidence/stage1_comp_p1_council_minutes_YYYYMMDD.md` | ✅                         |
| WP-6 | （任意）コード · manifest · UI 反映 PR   | 合議可決後 · **別 PR** · 本番 TOML 自動反映 **禁止**                | —（Q-CP1-6 否 · 起票なし） |

**WP-1〜4 は ops-safety**: 長時間 BT · **合議承認済み**（本 plan 起票 = 研究レーン可決の起票。実行前に batch minutes へ COMP-P1 行を追記すること）。

---

## 7. 命名（合議 · WP-5 のみ）

| ルール     | 内容                                                                                                                                           |
| ---------- | ---------------------------------------------------------------------------------------------------------------------------------------------- |
| タイミング | **生存後** — Optuna trial 番号を UI に出さない                                                                                                 |
| 入力       | 代表 trial の ③ · 参戦帯 · 券種 mix · Jaccard 表                                                                                               |
| 出力       | 日本語表示名 · `pro_race_tactic` API key · `PRESET_PR_REFERENCE_BANDS` 更新案                                                                  |
| 参照       | 旧 4 プリセット案 — [plan 2.3](./stage1_preset_design_and_execution_layers_20260620.md) · **コピー禁止**（標準帯は U0 積極実測に合わせ再算定） |

**例（仮 · 合議前）**

| 代表 archetype | 仮 UI 名候補 | 備考              |
| -------------- | ------------ | ----------------- |
| AT-01          | 勝負         | gamble 系         |
| AT-03          | 別券種       | 旧 defensive 後継 |
| AT-02          | 堅実         | steady 系         |

---

## 8. Done 条件（本 plan · COMP-P1 closed）

| #   | 条件                                                            |
| --- | --------------------------------------------------------------- |
| 1   | WP-0 manifest が Doctrine ②③ と突合済み                         |
| 2   | AT-01〜05 の Optuna + 生存スクリーン完走                        |
| 3   | ホールドアウト通過代表が **≥1** または **0** が evidence で明示 |
| 4   | K′ 提案 · Jaccard 表 · utility 表が review に掲載               |
| 5   | WP-5 合議で **個数 · 名称 · 本線差替可否** が可決               |
| 6   | `development-posture.md` §5.5 · `execution-backlog.md` を同期   |

**WP-6（実装反映）** は COMP-P1 closed **後** の別レーンとする。

---

## 9. リスク · 中止条件

| リスク                       | 対策                                                                     |
| ---------------------------- | ------------------------------------------------------------------------ |
| 全アーキタイプ survival 0    | **記録のみ** — 本線 3 枠維持を合議提案                                   |
| 生存 trial が 1 クラスタのみ | K′=1 · 2 枠本線を合議                                                    |
| Shadow BT 乖離               | WP-1 前に frame_unified 契約テスト 1 本                                  |
| 多重比較                     | アーキタイプ数 × trials を evidence 冒頭に開示 · DSR/PBSR follow-up 任意 |

---

## 10. 関連コマンド（参考 · 既存）

```bash
# 4961 6 候補比較（標準正本化の根拠）
uv run python scripts/run_standard_preset_candidate_comparison_audit.py

# PG-8 型 Shadow Optuna（契約テンプレ）
uv run task analysis:stage1-standard-pg8-shadow-optuna
```

---

## 11. 更新履歴

| 日付       | 内容                                                                                                            |
| ---------- | --------------------------------------------------------------------------------------------------------------- |
| 2026-06-22 | Q-CP1-8 フォロー [COMP-P2 closed](./stage1_comp_p2_at03_layer3_independent_plan_20260621.md) — 別券種差替見送り |
| 2026-06-21 | WP-1 Optuna 本実行 · WP-2 生存スクリーン · WP-3 クラスタ · WP-5 合議 — 生存 0 · 3 枠維持 · closed               |
