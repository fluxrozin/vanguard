# PATB-S2 券種固定③ 設計合議 — 議事録 — 2026-06-27

**正本 plan**: [stage1_preset_pattern_b_lineup_plan_20260625.md](../plans/stage1_preset_pattern_b_lineup_plan_20260625.md)  
**起票**: [stage1_patb_s2_bet_type_layer3_redesign_entry_20260627.md](./stage1_patb_s2_bet_type_layer3_redesign_entry_20260627.md)  
**前提合議**: [stage1_patb_s1s2_council_20260627.md](./stage1_patb_s1s2_council_20260627.md) · [PATB-4](./stage1_patb4_phase2_adoption_20260627.md) **rejected**

## 要点

- **結論**: 設計案 **S2-D1** · **S2-D2** を Shadow 探索に **可決** — 各 **160 trial 上限** · **並行実行可**
- **否決**: **S2-D0**（ROI 87% 台の Tier A 部分採用）— D1（ROI ≥100%）を緩めない
- **保留**: **S2-D3**（COMP-P2 F/G ハイブリッド）は D1/D2 完走後に再合議
- **本番 TOML 自動反映**: **禁止**（継続）· PATB-5 **deferred** 継続

---

## 1. 開催

| 項目   | 内容                                                                  |
| ------ | --------------------------------------------------------------------- |
| 合議日 | **2026-06-27**                                                        |
| レーン | **PATB-S2**（券種固定③ · 別券種設計変更）                             |
| 前提   | S1 **解消**（Jaccard 2.5%）· S2 **発動**（160 trial ROI 上限 90.97%） |

**固定正本（再探索禁止）**

| 項目     | 値                                                |
| -------- | ------------------------------------------------- |
| 標準     | **堅実** `steady_trial_v1`                        |
| 参戦     | Phase 1 Done（gate #79 hybrid）— **本番切替なし** |
| 評価 OOF | v2c 正本（FPA005 性能監査と同一）                 |
| 比較窓   | `2025-01-01--2026-06-07` · flat stake **100円**   |

---

## 2. 機械判定サマリー（PATB-3/4 正本）

| 指標                | PATB-4 最良（T#17 + gate #77） | Phase 2 閾値 |
| ------------------- | -----------------------------: | ------------ |
| ROI                 |                      **87.0%** | ≥ 100% (D1)  |
| 購入率              |                      **10.7%** | 10〜14% (D2) |
| vs 標準 Jaccard     |                       **2.5%** | < 40% (D3)   |
| vs 機会最大 Jaccard |                       **1.4%** | < 40% (D4)   |
| 160 trial ROI 上限  |                     **90.97%** | ≥ 100%       |
| ≥100% trial 数      |                          **0** | —            |

**診断**: 独立性（S1）は PG-7 decouple で達成済み。**ROI 回収**がボトルネック。hard G-CORR reject 付き ROI Optuna は全窓で baseline を下回った（[PATB-3](./stage1_patb3_defensive_pg7_reaudit_20260625.md) §2）。

---

## 3. 設計案（③ 身分 · PG-7 · stake）

③ は **trial 間で固定** — COMP-P2 と同型。②（MILP / ゲート）は ③ ごとに Optuna する。

### 3.1 S2-D1 — ソフト G-CORR + decouple 再探索

| 軸         | 内容                                                                                                                                         |
| ---------- | -------------------------------------------------------------------------------------------------------------------------------------------- |
| **③ 券種** | `def_bet_type_profile` **全4種**（default / win_heavy / exacta_only / no_trio）× `wide_policy` **3種**（orthogonal 優先 · legacy 除外可）    |
| **PG-7**   | `collect_steady_standard_purchased` 基準 · **hard G-CORR reject なし** · 目的関数は ROI 最大化 + G-CORR ペナルティ（既存 recovery ソフト版） |
| **stake**  | 比較窓 **flat 100円** · 購入後ゲートは **第2段**（decouple 候補 top-K のみ gate 80 trial）                                                   |
| **探索**   | decouple **80** + gate **80** = **160 trial 上限** · warm-start **T#17 任意**（固定しない）                                                  |
| **狙い**   | hard reject が ROI 上限を押し下げた仮説を検証する                                                                                            |

**参照コマンド（Shadow）**

```bash
uv run task analysis:stage1-deploy-defensive-decouple-optuna -- --trials 80 --seed 43
uv run task analysis:stage1-deploy-pg7-defensive-roi-recovery-optuna -- --trials 80 --seed 43
uv run task analysis:stage1-deploy-pg7-defensive-gate-recovery -- --trials 80 --seed 43
```

### 3.2 S2-D2 — 券種プロファイル固定 + ゲート主軸二段

| 軸         | 内容                                                                                                                                 |
| ---------- | ------------------------------------------------------------------------------------------------------------------------------------ |
| **③ 券種** | **`exacta_only` または `no_trio` 固定**（2 系統を **別 job**）+ `wide_policy=orthogonal_profile` または `wide_only_post`             |
| **PG-7**   | decouple は **T#17 構造固定**（MILP 再探索 **40 trial 以内**）· 探索中の硬制約は **Jaccard ≤ 5%** のみ（G-CORR は事後評価）          |
| **stake**  | **ゲート recovery 先行** — gate **#77**（`halt_month_08` · odds band exclude）を **seed** · gate Optuna **80 trial** · decouple 固定 |
| **探索**   | ③ 系統 **2** ×（gate 80 + decouple 40）≤ **160 / 系統**                                                                              |
| **狙い**   | 標準の部分集合を **券種身分で脱却** · gate #77 の +10.3pp を軸に 100% 到達を狙う                                                     |

**参照コマンド（Shadow）**

```bash
uv run task analysis:stage1-deploy-pg7-defensive-gate-recovery \
  -- --cache-root artifacts/monitoring/stage1_patb3_defensive_pg7/defensive_decouple_purchased_cache \
     --trials 80 --seed 44
```

③ 固定は remediation export（`bet_type_profile` 上書き）を **WP-1** で実装する。

### 3.3 S2-D3 — COMP-P2 F/G ハイブリッド（保留案）

| 軸         | 内容                                                                  |
| ---------- | --------------------------------------------------------------------- |
| **③ 券種** | DEF-03-**G** seed（`def_s1_ev_strict`）+ PG-7 participation alignment |
| **PG-7**   | greedy · 参戦帯 **10〜14%** を目的関数に硬組み込み                    |
| **stake**  | hybrid gate（global + per-bet-type）                                  |
| **状態**   | **本合議では起票しない** — D1/D2 が S2-R（rejected）のとき再合議      |

**根拠**: [COMP-P2](./stage1_comp_p2_council_minutes_20260622.md) で F/G が独立化方向として最有力だったが、参戦帯・月次相関で脱落。

### 3.4 S2-D0 — Tier A 部分採用（却下案）

| 軸   | 内容                                                          |
| ---- | ------------------------------------------------------------- |
| 提案 | ROI **87〜91%** · 独立性合格を **Shadow Tier A** として文書化 |
| 問題 | plan §4.3 **D1** と PATB-4 **rejected** と矛盾 · 本番昇格不可 |

---

## 4. 決議

| 票番       | 質問                                                                                                     | 結果     | 採用内容                                                               |
| ---------- | -------------------------------------------------------------------------------------------------------- | -------- | ---------------------------------------------------------------------- |
| **Q-S2-1** | 設計案 **2 本以上**を列挙し正本化するか                                                                  | **可決** | **S2-D1** · **S2-D2** · 保留 **S2-D3** · 却下案 **S2-D0** を §3 に記録 |
| **Q-S2-2** | **S2-D1** を Shadow Optuna に着手するか                                                                  | **可決** | decouple 80 + recovery/gate 80 · **hard G-CORR なし**                  |
| **Q-S2-3** | **S2-D2** を Shadow Optuna に **並行**着手するか                                                         | **可決** | ③ `exacta_only` / `no_trio` **2 job** · gate seed #77                  |
| **Q-S2-4** | **S2-D3** を本合議で着手するか                                                                           | **否**   | D1/D2 完走後に **再合議**                                              |
| **Q-S2-5** | **S2-D0**（87% 台 Tier A 部分採用）を認めるか                                                            | **否**   | **D1 ≥100%** を維持 · Shadow も **adoption evidence なし**             |
| **Q-S2-6** | Done 条件を [entry](./stage1_patb_s2_bet_type_layer3_redesign_entry_20260627.md) §3 のまま機械判定するか | **可決** | D1〜D4 正本 · 未達時 **S2-R** → rejected                               |
| **Q-S2-7** | **PATB-5** manifest/UI を着手するか                                                                      | **否**   | Phase 2 Done 未達 — **deferred** 継続                                  |
| **Q-S2-8** | **本番 TOML 自動反映** を禁止し続けるか                                                                  | **可決** | `production_toml_auto_apply: false` **継続**                           |

### 4.1 Q-S2-5 の理由（S2-D0 否決）

独立性は達成済みだが、**回収率 100% 未満**のまま Shadow を「採用済み」とすると、月次 FPA と plan の Done 定義が矛盾する。S2 は **設計変更で D1 到達を再試行**するレーンであり、**基準緩和ではない**。

---

## 5. 合議後アクション

| 優先 | アクション                                           | 設計案 | 状態        |
| ---- | ---------------------------------------------------- | ------ | ----------- |
| 1    | WP-0 設計 manifest JSON 固定                         | 共通   | **次**      |
| 2    | S2-D1 Shadow Optuna 実行                             | D1     | **着手可**  |
| 3    | S2-D2 ③ 固定 remediation + gate Optuna               | D2     | **着手可**  |
| 4    | PATB-4 形式の採用判定 evidence（`patb_s2_adoption`） | 共通   | Optuna 後   |
| 5    | FPA005 再監査（continue_review 維持確認）            | 共通   | adoption 後 |

**WP-0 正本（予定）**: `artifacts/monitoring/stage1_patb_s2/patb_s2_design_manifest.json`

**停止**: 160 trial / 設計案あたりで D1 未達 → **S2-R** · manifest 不変 · [entry](./stage1_patb_s2_bet_type_layer3_redesign_entry_20260627.md) §4 参照。

---

## 6. 本番状態（合議後 · 即時）

| 項目               | 状態                                         |
| ------------------ | -------------------------------------------- |
| 本番 3 枠 UI       | **不変**（標準 / 利益最大 / 別券種）         |
| trial_presets      | **Shadow のみ** — steady · l4 · 旧 defensive |
| PATB-5             | **deferred**                                 |
| 本番 TOML 自動反映 | **禁止**                                     |

---

## 7. 更新履歴

| 日付       | 内容                                        |
| ---------- | ------------------------------------------- |
| 2026-06-27 | 初版 — S2-D1/D2 可決 · S2-D0 否決 · D3 保留 |
