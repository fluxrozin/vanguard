# Doctrine Integration §10 #22 — 層 B+ 強化・forward 代替禁止 合議準備パック — 2026-05-28

## 1. 目的と位置づけ

| 項目   | 内容                                                                                                                                                                        |
| ------ | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 対象   | **Plan §10 #22** — 層 B+ 強化トラック採用と forward（層 A）代替禁止の再確認                                                                                                 |
| 判定者 | 運用責任者 + モデル責任者 + 思想責任者                                                                                                                                      |
| 正本   | Plan §4.7 / §4.7.6、checklist §2.2 / §3、runbook §0.8                                                                                                                       |
| 改定案 | [Plan §4.7 改定案](../../history/plans/doctrine-integration/doctrine-integration-plan-amendment-4.7-layer-b-plus.md)                                                        |
| 本書   | **合議前配布用**。決議は `doctrine_integration_s10_22_layer_b_plus_council_minutes_<yyyymmdd>.md` / `doctrine_integration_s10_22_layer_b_plus_council_ballot_<yyyymmdd>.md` |

**スコープ外（本合議では判定しない）**

- Gate 1–4 **正式通過判定** — 層 A forward 必須（2026-05-28 延期可決済み）
- 採用ゲート数値（`n_bets ≥ 150` 等）の緩和 — §0.3 不変条件
- P5 Stage 3 / Gate 4 の **4 週短縮** — §4.7.6 で禁止

---

## 2. 背景 — 論点の発端

| 論点                           | 内容                                                                                                                               |
| ------------------------------ | ---------------------------------------------------------------------------------------------------------------------------------- |
| スケジュール加速               | 加速 10 週・Gate 1–3 層 A 2 週短縮は **済**。残りは **カレンダー週 + DB 到達**                                                     |
| 過去週で Gate を早く通せないか | **層 B**（w06–w14 replay）は **消化済**。Gate 正式の代替には **ならない**（§4.7.1）                                                |
| w19/w20 前倒し試行             | 層 A 週マップ差し替え → n_bets=**5**/週で gate 未達 → [revert](./doctrine_integration_forward_week_revert_20260525.md)（観測のみ） |
| DB 待ち期間の活用              | プローブ・dry-run・P17 監視は実施済 — **公式ルールが未整備**                                                                       |

**合議の位置づけ**: 「過去週テストでカレンダー待ちを省略する」案を **否認**し、待機期の **層 B+ replay** を Plan 上に新設する。

---

## 3. 三層モデル（改定後）

| 層     | 名称                | 週           | Gate 正式    | evidence                         |
| ------ | ------------------- | ------------ | ------------ | -------------------------------- |
| **A**  | forward 正式        | 新週 w23〜   | **§A 正本**  | `gate<n>_<date>.md` §A           |
| **B**  | 3 ストラタ replay   | 過去週       | 代替不可     | 同上 §B                          |
| **B+** | 待機期・Gate 間補強 | 過去週・日次 | **効力なし** | `gate<n>_layer_b_plus_<date>.md` |

### 3.1 層 B+ 許可活動（B+-1 〜 B+-7）

| ID   | 内容                         | コマンド / スクリプト                                |
| ---- | ---------------------------- | ---------------------------------------------------- |
| B+-1 | 日次 forward プローブ        | `uv run task analysis:probe-doctrine-forward-weeks`  |
| B+-2 | dry-run                      | `run_doctrine_layer_a_weekly.sh YYYYwWW --dry-run`   |
| B+-3 | 後期ストラタ追加 replay      | `rerun-portfolio-audit-week`（w18–w21 等）           |
| B+-4 | prod TOML 変更後の過去週監査 | ⅛ Kelly + kl_filter 後 w10–w13 再 replay（出力分離） |
| B+-5 | P5 再集計                    | `analysis:p5-stage2-adoption-gate-report` 等         |
| B+-6 | P17 Stage 5 監視             | `scripts/monitor_p17_stage5.sh`                      |
| B+-7 | Gate evidence 下書き         | §B 完成・§A 空欄テンプレ                             |

### 3.2 層 B+ 禁止

- 過去週を Gate evidence **§A** に転記
- `DOCTRINE_FORWARD_WEEKS` の Gate 正式用差し替え
- `progress.json` 本番正本の過去週上書き
- 層 B+ PASS を **Prod GO** の唯一根拠にする

---

## 4. 決議事項 — §10 #22

| ID         | 論点                                        | 推奨     |
| ---------- | ------------------------------------------- | -------- |
| **S10-22** | 層 B+ 採用 + forward 代替禁止の Plan 明文化 | **案 A** |

### 4.1 選択肢

| 案    | 内容                                                                            | 推奨           |
| ----- | ------------------------------------------------------------------------------- | -------------- |
| **A** | 層 B+ を Plan §4.7.1a / runbook §0.8.4 に追記。過去週の Gate §A 代用は **禁止** | **✅**         |
| B     | 現状維持（口頭規律のみ。w19/w20 型試行の再発リスク）                            | —              |
| C     | 条件付きで過去週を §A 代用（`n_bets ≥ 150` 週のみ）                             | **非推奨**     |
| D     | 標準 16 週トラックへ降格                                                        | 本論点と無関係 |

### 4.2 案 C を非推奨とする根拠

| 根拠         | データ                                                                                                               |
| ------------ | -------------------------------------------------------------------------------------------------------------------- |
| w19/w20      | n_bets=**5**/週 — [amendment](./doctrine_integration_forward_week_amendment_20260525.md)                             |
| w10–w13 層 B | P5 採用ゲート **gate 未達**（ROI 0.75）— [adoption gate](./doctrine_integration_P5_stage2_adoption_gate_20260527.md) |
| §4.7.1       | 層 B / B+ と層 A の **混在禁止**                                                                                     |

### 4.3 案 A 可決時の Plan / runbook パッチ

| 対象             | 内容                       |
| ---------------- | -------------------------- |
| Plan §4.7.1a     | 層 B+ 定義・証跡命名       |
| Plan §4.7.6 末尾 | 層 B+ は加速上限を変えない |
| Plan §10 #22     | 本合議の結論を 1 行登録    |
| runbook §0.8.4   | 待機期日次ルーチン         |
| checklist §4.26  | #22 合議記録               |

**タイムライン**: 案 A 可決でも **Gate 日付は前倒ししない**（w23 到達 → 層 A 2 週 / Gate 4 4 週は不変）。

---

## 5. 待機期オペレーション正本（案 A 可決後）

### 5.1 日次

```bash
uv run task analysis:probe-doctrine-forward-weeks
# forward_week_probe_latest.json — p0_ready / w1_ready
```

### 5.2 w22 到達（P0）

```bash
WEEK_LABEL=2026w22 TEST_END=2026-05-31 WEEK_PROBE_START=2026-05-25 WEEK_PROBE_END=2026-05-31 \
  bash scripts/ops/p0a_w21_full_chain.sh 2>&1 | tee logs/p0a_w22_$(date +%Y%m%d).log
```

### 5.3 w23 到達（層 A 開始）

```bash
bash scripts/run_doctrine_layer_a_weekly.sh 2026w23
uv run task analysis:export-doctrine-gate1-forward-evidence
```

### 5.4 層 B+ 任意（prod TOML 監査例）

```bash
uv run task analysis:rerun-portfolio-audit-week -- \
  --week-label 2026w10 \
  --portfolio-config-path configs/portfolio/budget_profile_5000_180000.toml \
  --variant-label prod_post_p3_go \
  --no-sync-run-meta
```

証跡: `docs/analysis/evidence/doctrine_integration_layer_b_plus_<topic>_<yyyymmdd>.md`

---

## 6. 合議前タスク

| #   | タスク                     | 状態 | 証跡                                                                                                          |
| --- | -------------------------- | ---- | ------------------------------------------------------------------------------------------------------------- |
| 1   | 改定案起票                 | ✅   | [amendment](../../history/plans/doctrine-integration/doctrine-integration-plan-amendment-4.7-layer-b-plus.md) |
| 2   | 合議パック配布             | ✅   | 本書                                                                                                          |
| 3   | §10 #22 合議実施           | ⏳   | minutes / ballot                                                                                              |
| 4   | Plan §4.7.1a 反映 PR       | ⏳   | 案 A 可決後                                                                                                   |
| 5   | runbook §0.8.4 反映        | ⏳   | 案 A 可決後                                                                                                   |
| 6   | 初回 layer_b_plus evidence | ⏳   | 案 A 可決後・B+-4 実行時                                                                                      |

---

## 7. 参加者・配布物

| 役割         | 配布物                                                                                                                                                                    |
| ------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 運用責任者   | 本 pack + [lane batch](./doctrine_integration_lane1_lane2_batch_20260528.md) + runbook §0.8.4 草案                                                                        |
| モデル責任者 | 本 pack + [w19/w20 amendment](./doctrine_integration_forward_week_amendment_20260525.md) + [P5 adoption gate](./doctrine_integration_P5_stage2_adoption_gate_20260527.md) |
| 思想責任者   | 本 pack + 改定案 §3 三層モデル + Plan §0.3 不変条件確認                                                                                                                   |

---

## 8. 反映先（案 A 可決時）

| 決議    | 更新先                                                                                         |
| ------- | ---------------------------------------------------------------------------------------------- |
| S10-22  | checklist §4.26、`plan.md` §4.7.1a / §10 #22、`runbook.md` §0.8.4                              |
| w19/w20 | 層 B+ **観測 replay 事例**として cross-link（`DOCTRINE_FORWARD_WEEKS` 変更履歴は revert 正本） |

---

## 参照

- [改定案](../../history/plans/doctrine-integration/doctrine-integration-plan-amendment-4.7-layer-b-plus.md)
- [pending closure minutes](./doctrine_integration_pending_closure_council_minutes_20260528.md) — Gate 延期可決
- [forward revert](./doctrine_integration_forward_week_revert_20260525.md)
- [checklist §4.26](../../history/plans/doctrine-integration/doctrine-integration-checklist.md)
