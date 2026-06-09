# v34 Phase M: production-like shadow run execution design

Status: **M0.4–M1.1 完了 · M1 日次 shadow 観測継続中**  
Related: [`v33_phase_l_shadow_run_design.md`](../phase-remediation/v33_phase_l_shadow_run_design.md) · [`t6_native_ev_phase_l_conclusion_20260603.md`](../../../analysis/evidence/t6_native_ev_phase_l_conclusion_20260603.md) · 監査 [`plan_implementation_audit_20260603.md`](../../../review/plan_implementation_audit_20260603.md) AUD-16

---

## 1. 背景（Phase L L0.4 凍結結論）

Phase L は過去データ上の production-like shadow design 診断を完了し、以下を凍結した。

| 位置づけ | scenario                          | frozen verdict                          |
| -------- | --------------------------------- | --------------------------------------- |
| 基準     | `L0_baseline_shadow`              | `monitor_only`                          |
| 本線     | `L2_combined_conservative_shadow` | `primary_shadow_run_candidate`          |
| 比較     | `L1_wide_core_top3_shadow`        | `keep_as_simple_shadow_baseline`        |
| 感度     | `L3_wide_core_top1_sensitivity`   | `sensitivity_only_due_to_thin_coverage` |

Phase L が「historical ticket frame 上の shadow design 診断」であるのに対し、Phase M は **実運用に近い形で shadow ticket を生成・記録・照合する実行設計**である。

**adoption: `not_approved`**（ROI 依然 100% 未満）

---

## 2. 目的

L2 primary / L1 comparator / L3 sensitivity を **slice 定義を変更せず** 固定したまま、実購入に接続せず、レース前に shadow ticket を生成し、レース後に結果照合して **再現性・安定性・運用可能性** を確認する。

Phase M で L2 の中身を調整しないことが重要である。

---

## 3. 基本方針（scenario 固定）

| 位置づけ | scenario                          | 扱い               |
| -------- | --------------------------------- | ------------------ |
| 本線     | `L2_combined_conservative_shadow` | primary shadow-run |
| 比較     | `L1_wide_core_top3_shadow`        | simple comparator  |
| 感度     | `L3_wide_core_top1_sensitivity`   | sensitivity only   |
| 基準     | `L0_baseline_shadow`              | offline reference  |

slice 定義は Phase L の `build_l_scenario_frames` をそのまま使用する。`scenario_definition_hash` で凍結を機械的に追跡する。

---

## 4. pre-race / post-race 分離（必須）

shadow run は **レース前生成** と **レース後評価** を必ず分離する。

### pre-race phase

- 予測・オッズ・候補 ticket を入力
- L0/L1/L2/L3 の shadow ticket を生成
- 生成時点の snapshot を保存
- **購入しない**（`purchase_executed=false`）

### post-race phase

- 確定結果・払戻を取得
- pre-race artifact の shadow ticket と照合
- ROI / drawdown / rolling ROI / skipped opportunity を更新

分離しないと「結果を見た後に ticket が作られていないか」の検証可能性が弱くなる。

---

## 5. 成果物

| 種別              | パス                                                                              |
| ----------------- | --------------------------------------------------------------------------------- |
| 計画書            | `docs/history/plans/phase-remediation/v34_phase_m_shadow_run_execution_design.md` |
| 実装              | `src/vanguard/analysis/t6_native_ev_shadow_run_execution.py`                      |
| pre-race バッチ   | `scripts/run_phase_m_shadow_run_pre_race_batch.py`                                |
| settlement バッチ | `scripts/run_phase_m_shadow_run_settlement_batch.py`                              |
| pre-race JSON     | `artifacts/shadow_run/pre_race/t6_native_ev_shadow_tickets_YYYYMMDD.json`         |
| settlement JSON   | `artifacts/shadow_run/settlement/t6_native_ev_shadow_settlement_YYYYMMDD.json`    |
| evidence          | `docs/analysis/evidence/t6_native_ev_shadow_run_execution_YYYYMMDD.md`            |

### pre-race ticket 最低フィールド

| フィールド                 | 説明                            |
| -------------------------- | ------------------------------- |
| `race_id`                  | レース ID                       |
| `race_date`                | レース日                        |
| `scenario_id`              | L0/L1/L2/L3 scenario ID         |
| `ticket_id`                | 決定論的 ID                     |
| `bet_type`                 | 券種                            |
| `selection`                | 馬番/組み合わせ文字列           |
| `score_snapshot`           | 生成時 score 列スナップショット |
| `odds_snapshot`            | 生成時 odds スナップショット    |
| `stake_unit`               | 固定 1 unit                     |
| `generated_at`             | 生成 UTC タイムスタンプ         |
| `input_data_hash`          | 入力 pool のハッシュ            |
| `scenario_definition_hash` | 凍結 scenario 定義のハッシュ    |
| `purchase_executed`        | 常に `false`                    |

---

## 6. 実装ステップ

| ID   | 内容                                             | 状態                                                                                                                                            |
| ---- | ------------------------------------------------ | ----------------------------------------------------------------------------------------------------------------------------------------------- |
| M0.0 | 本計画書起票 · Phase L 背景固定                  | ✅                                                                                                                                              |
| M0.1 | pre-race / post-race artifact schema 定義        | ✅                                                                                                                                              |
| M0.2 | scenario hash 固定 · pre-race ticket 生成        | ✅                                                                                                                                              |
| M0.3 | settlement 診断 · operational checks             | ✅                                                                                                                                              |
| M0.4 | 初回 shadow run 診断実行 · evidence 固定         | ✅ **2026-06-03** — [`t6_native_ev_shadow_run_execution_20260603.md`](../../../analysis/evidence/t6_native_ev_shadow_run_execution_20260603.md) |
| M1.0 | 日次観測ループ（pre-race → settlement → rollup） | ✅ **2026-06-03**                                                                                                                               |
| M1.1 | 観測メトリクス横断 rollup                        | ✅ **2026-06-03** — `artifacts/monitoring/shadow_run/phase_m_observation_rollup_latest.json`                                                    |
| M1.2 | **日次 shadow 観測継続**（運用）                 | 🟡 **進行中** — `scripts/run_phase_m_shadow_run_daily.sh` · `analysis:run-phase-m-shadow-run-daily-batch`                                       |

### 実行コマンド

```bash
# 日次一括（推奨）
bash scripts/run_phase_m_shadow_run_daily.sh
# または
uv run task analysis:run-phase-m-shadow-run-daily-batch -- --require-operational-pass

# 分割実行
uv run task analysis:run-phase-m-shadow-run-pre-race-batch
uv run task analysis:run-phase-m-shadow-run-settlement-batch

# rollup のみ再生成
uv run task analysis:run-phase-m-shadow-observation-rollup
```

---

## 7. Non-goals

- 実購入しない
- IPAT / Playwright / 投票連携しない
- gate を変更しない
- 券種構成を変更しない
- stake sizing を最適化しない
- L1/L2/L3 の slice 定義を変更しない
- ROI を見て閾値を調整しない
- adoption / production activation 判定を出さない

---

## 8. 合格条件（初回 · ROI ではなく運用破綻しないこと）

| 判定       | 条件                                                     |
| ---------- | -------------------------------------------------------- |
| 再現性     | 同じ入力・同じ scenario hash で同じ ticket が出る        |
| 監査性     | pre-race ticket と post-race settlement が分離されている |
| 非購入性   | `purchase_executed=false` が保証される                   |
| 安定性     | L2 が L1/L0 比で大崩れしない                             |
| coverage   | L2 の対象レース数・ticket 数が極端に薄くない             |
| 外れ値耐性 | top payout 除外後も説明可能                              |
| 運用性     | 日次・週次でレポートを作れる                             |

---

## 9. 禁止 (継続)

- D6_t6 gate 再チューニング
- EV 帯閾値再探索
- 券種構成の本番確定変更
- 実購入ロジック変更
- stake sizing 最適化
- adoption / freeze / production 投入
- Phase L / K verdict 閾値の後付け調整

---

## 10. M0.4 closing note（2026-06-03 固定）

M0.4 completed. Phase M is fixed as an operational audit layer for non-purchase shadow execution.
L2/L1/L3/L0 were executed and settled from pre-race artifacts with 100% settlement join coverage.
The result validates execution integrity, not adoption.

**M0.4 結論（凍結）**

| 項目                         | 値                                                                                                                          |
| ---------------------------- | --------------------------------------------------------------------------------------------------------------------------- |
| m04_verdict                  | `initial_shadow_run_operationally_valid`                                                                                    |
| adoption                     | `not_approved`                                                                                                              |
| production_activation        | `not_approved`                                                                                                              |
| purchase_logic_change        | `none`                                                                                                                      |
| gate / stake / scenario 変更 | `none`                                                                                                                      |
| evidence                     | [`t6_native_ev_shadow_run_execution_20260603.md`](../../../analysis/evidence/t6_native_ev_shadow_run_execution_20260603.md) |

**工程分岐**

- **Phase M**: 日次 shadow 観測ループとして継続（pre-race → settlement）。主目的は ROI ではなく監査メトリクスの蓄積である。
- **P0**: 次の性能・戦術・Doctrine 系の主開発に戻す。
- **L2**: primary shadow-run として監視対象に固定（実購入接続禁止）。
- **L1**: comparator として維持。
- **L3**: sensitivity として維持。

Next development focus may return to the P0 track, while Phase M continues as a daily pre-race → settlement observation loop.

### 日次観測メトリクス（Phase M 継続時）

ROI を主目的とせず、以下を淡々と蓄積する。

| メトリクス                     | 目的                         |
| ------------------------------ | ---------------------------- |
| `join_coverage`                | pre-race ↔ settlement 照合率 |
| `purchase_executed_false_rate` | 非購入性の継続確認           |
| `scenario_hash_consistency`    | Phase L slice 凍結の追跡     |
| `input_hash_consistency`       | 入力データの追跡             |
| L2 ticket coverage             | shadow-run 観測可能性        |
| L2 vs L1 skipped_delta         | comparator 比較              |
| L2 vs L1 drawdown              | 安定性                       |
| top payout sensitivity         | 外れ値耐性                   |
| daily artifact completeness    | 運用完全性                   |

### selection canonical format（固定）

券種別 selection は以下の canonical format を用いる（float 馬番禁止）。

| 券種     | 形式               | 例             |
| -------- | ------------------ | -------------- |
| win      | `win:{n}`          | `win:7`        |
| wide     | `wide:{n}-{m}`     | `wide:1-5`     |
| quinella | `quinella:{n}-{m}` | `quinella:1-5` |
| exacta   | `exacta:{n}>{m}`   | `exacta:1>5`   |
