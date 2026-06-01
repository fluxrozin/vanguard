# Plan §4.7 改定案 — 層 B+ 強化トラック（forward 規律維持）

## 0. 文書の位置づけ

| 項目       | 内容                                                                                                                                                                                                                      |
| ---------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 対象正本   | [`doctrine-integration-plan.md`](./doctrine-integration-plan.md) §4.7 / §4.7.6 / §7.5                                                                                                                                     |
| 関連       | [`doctrine-integration-checklist.md`](./doctrine-integration-checklist.md) §0 / §2.2 / §3                                                                                                                                 |
| 起票日     | 2026-05-28                                                                                                                                                                                                                |
| ステータス | **§10 #22 案 A 可決・Plan/runbook 反映済**（2026-05-28）                                                                                                                                                                  |
| 合議       | [minutes](../../docs/analysis/evidence/doctrine_integration_s10_22_layer_b_plus_council_minutes_20260528.md) / [ballot](../../docs/analysis/evidence/doctrine_integration_s10_22_layer_b_plus_council_ballot_20260528.md) |

本改定案は、**カレンダー週待ちを過去週 replay で置き換える**提案を整理し、**採用しない理由と、代替として有効な強化策**を Plan 上に明文化するものである。

---

## 1. 背景・課題

### 1.1 現状

- 採用トラックは **加速 10 週（A1–A10）**。Gate 1–3 の層 A は **連続2週**まで短縮済み（2026-05-25 合議）。
- **層 B**（w06–w14 等の過去週 replay）は Merge GO / Gate rehearsal として **消化済み**。
- **層 A**（W1=2026w23 〜）は DB 0 行のため未開始。Gate 正式 6 件は **2026-05-28 延期可決**済み。

### 1.2 検討された短縮案と結果

| 案                        | 内容                               | 結果                                                                                                                                           |
| ------------------------- | ---------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------- |
| **超加速（10週→8週）**    | Gate 1–3 を 2週→1週、P5 を 4週→2週 | Plan 未規定。P5 は **短縮不可**（§4.7.6）。`n_bets ≥ 150` 未達リスク                                                                           |
| **過去週を層 A 代用**     | W1/W2 を w19/w20 に前倒し          | **観測試行のみ**。各週 n_bets=**5** で gate 未達 → [revert](../../docs/analysis/evidence/doctrine_integration_forward_week_revert_20260525.md) |
| **層 B PASS = Gate 正式** | rehearsal を正式判定に昇格         | §4.7.1 **混在禁止**・レジーム偏り・本番パイプライン未検証                                                                                      |

### 1.3 改定の目的

1. **forward 規律（層 A）を維持**したまま、DB 待ち期間の**実効活用**を最大化する。
2. 「過去週でテストできないか」への回答を Plan 上で**一意に**固定する（層 B / 層 B+ / 層 A の三層）。
3. 将来の再議論コストを下げる（w19/w20 型の前倒し試行を **層 B+ に限定**する）。

---

## 2. 改定の結論（要約）

| 区分                     | 改定                                                                |
| ------------------------ | ------------------------------------------------------------------- |
| **層 A（forward 正式）** | **変更しない** — Gate 通過の正本。カレンダー新週必須                |
| **層 B（既存）**         | **変更しない** — 3 ストラタ replay。Gate 代替不可                   |
| **層 B+（新設）**        | **追加** — 待機期・Gate 間の**補強 replay**。Gate §A 表には載せない |
| **採用ゲート数値**       | **変更しない** — §0.3 不変条件                                      |
| **P5 Stage 3 / Gate 4**  | **4 週短縮不可** — 維持                                             |

**推奨**: 案 **A（層 B+ 採用・forward 代替禁止）** を §10 #22 として可決する。

---

## 3. 三層モデル（改定後 §4.7.1 追補案）

### 3.1 役割一覧

| 層     | 名称                    | 週の取り方                                 | Gate 正式 | evidence 節                                             |
| ------ | ----------------------- | ------------------------------------------ | --------- | ------------------------------------------------------- |
| **A**  | forward 正式判定        | 新週到達後・連続2週（G1–3）/ 4週（G4・P5） | **正本**  | Gate evidence **§A**                                    |
| **B**  | 複数時期リハーサル      | 過去週・3 ストラタ（早期/中期/後期）       | 代替不可  | Gate evidence **§B**                                    |
| **B+** | **待機期・Gate 間補強** | 過去週・**任意追加**（下記 §3.2）          | 代替不可  | **`gate<n>_layer_b_plus_<date>.md`**（Gate 本編と分離） |

### 3.2 層 B+ で許可する活動

DB / カレンダー待ち中、または Gate N の層 A 消化中に **追加実行してよい** replay（すべて `--no-sync-run-meta` / 分離 output）:

| ID       | 内容                         | 典型コマンド / スクリプト                           | Gate への効力                                |
| -------- | ---------------------------- | --------------------------------------------------- | -------------------------------------------- |
| **B+-1** | 日次 forward プローブ        | `uv run task analysis:probe-doctrine-forward-weeks` | 到達トリガのみ                               |
| **B+-2** | 到達前 dry-run               | `run_doctrine_layer_a_weekly.sh YYYYwWW --dry-run`  | 手順検証                                     |
| **B+-3** | 後期ストラタ追加 replay      | w18–w21 等、`rerun-portfolio-audit-week`            | §B 補足・合議資料                            |
| **B+-4** | 現行 prod TOML の過去週監査  | ⅛ Kelly + kl_filter 反映後の w10–w13 再 replay      | **Prod GO 後の差分記録**（Gate §A ではない） |
| **B+-5** | P5 disagreement / FNR 再集計 | `analysis:p5-*` 系                                  | 層 A 到達後の合議準備                        |
| **B+-6** | P17 Stage 5 HTTP 監視        | `scripts/monitor_p17_stage5.sh`                     | Gate 4 前提の運用確認                        |
| **B+-7** | Gate evidence 下書き         | §B 完成・§A 空欄テンプレ                            | 合議短縮                                     |

### 3.3 層 B+ で**禁止**する活動

| 禁止                                            | 理由                                       |
| ----------------------------------------------- | ------------------------------------------ |
| 過去週結果を Gate evidence **§A** に転記        | §4.7.1 混在禁止                            |
| `DOCTRINE_FORWARD_WEEKS` の Gate 正式用差し替え | w19/w20 試行で revert 済み                 |
| 採用ゲート閾値の緩和（`n_bets` 等）             | §0.3 不変条件                              |
| `progress.json` 本番正本の過去週上書き          | runbook §0.8.2                             |
| 層 B+ PASS を **Prod GO** の唯一根拠にする      | Prod GO は B 中期4週 + **A 2週**（§4.7.6） |

### 3.4 w19/w20 前倒し試行の位置づけ（改定）

| 旧解釈                      | 改定後                                                                                                                       |
| --------------------------- | ---------------------------------------------------------------------------------------------------------------------------- |
| 層 A forward の週マップ変更 | **層 B+ 観測 replay** に分類                                                                                                 |
| Gate 1 セッション B の根拠  | **使用しない**（n_bets 未達のため）                                                                                          |
| 証跡                        | [amendment](../../docs/analysis/evidence/doctrine_integration_forward_week_amendment_20260525.md) を **B+-3 事例**として参照 |

---

## 4. Plan 条文パッチ案（可決後に plan.md へ反映）

### 4.1 §4.7.1 末尾追記

```markdown
#### 4.7.1a 層 B+（待機期・Gate 間補強）

層 B の 3 ストラタを完走した後も、**層 A 未到達**または **Gate 層 A 消化中**は、§4.7.1a チェックリスト（runbook §0.8.4）に従い **層 B+ replay** を追加実行してよい。

- 層 B+ の PASS は Gate 正式判定の**代替にならない**。
- 証跡は `docs/analysis/evidence/doctrine_integration_gate<n>_layer_b_plus_<yyyymmdd>.md` または `doctrine_integration_layer_b_plus_<topic>_<yyyymmdd>.md` とし、Gate 正式 evidence の **§A / §B と混在させない**。
- 過去週を `DOCTRINE_FORWARD_WEEKS` に写す前倒し試行は、層 B+ **観測 replay** に限定し、Gate §A 表には載せない（2026-05-25 w19/w20 事例）。
```

### 4.2 §4.7.6 末尾追記

```markdown
**層 B+ と加速の関係**: 加速トラックで層 B を日次消化済みの場合、さらなるスケジュール短縮は **層 A カレンダー週**にのみ依存する。層 B+ は待機期の品質確保であり、Gate 1–3 の 2 週短縮・Gate 4 / P5 の 4 週維持を**変更しない**。
```

### 4.3 §10 合議事項 #22（新規）

| #   | 論点                                              | 推奨                                                                           |
| --- | ------------------------------------------------- | ------------------------------------------------------------------------------ |
| 22  | 層 B+ 強化トラック採用と forward 代替禁止の再確認 | **案 A 可決**: §4.7.1a を Plan に追記。過去週の Gate §A 代用は**禁止**を明文化 |

---

## 5. runbook / checklist 同期（可決後タスク）

### 5.1 runbook §0.8.4 新設（案）

```markdown
#### 0.8.4 層 B+（待機期・Gate 間補強）

層 A 未到達時の日次〜週次ルーチン。Gate 正式の代替ではない。

1. `uv run task analysis:probe-doctrine-forward-weeks` — `p0_ready` / `w1_ready` 確認
2. ready 前: 対象週 `--dry-run` のみ
3. ready 後: `run_doctrine_layer_a_weekly.sh` → `export-doctrine-gate1-forward-evidence`
4. 任意: prod TOML 変更後の w10–w13 再 replay（出力分離）
5. P17: `monitor_p17_stage5.sh` 週次
6. 証跡: `doctrine_integration_layer_b_plus_<yyyymmdd>.md`
```

### 5.2 checklist 追記（§0 または §2.2 下）

- [ ] §10 #22 合議可決 — 層 B+ 採用
- [ ] Plan §4.7.1a / runbook §0.8.4 反映
- [ ] w19/w20 試行を層 B+ 事例として cross-link

---

## 6. 合議バロット（§10 #22 案 A）

| 選択肢        | 内容                                                                                                     |
| ------------- | -------------------------------------------------------------------------------------------------------- |
| **A（推奨）** | 層 B+ を採用。forward（層 A）代替は**禁止**を Plan §4.7.1a に明文化。待機期は §0.8.4 ルーチンで品質確保  |
| B             | 層 B+ は採用せず現状維持（口頭規律のみ）                                                                 |
| C             | 過去週を Gate §A 代用に**条件付き許可**（`n_bets ≥ 150` 週のみ）— **非推奨**（w19/w20 実績・混在リスク） |
| D             | 標準 16 週トラックへ降格                                                                                 |

**案 C を非推奨とする根拠**:

- w19/w20: n_bets=5/週 — 閾値を満たす週が稀
- w10–w13 層 B: P5 採用ゲート **gate 未達**（ROI 0.75）— 正式昇格しても Gate 4 不通過
- 層 B 中期と層 A 正式週の**二重計上**リスク

---

## 7. 待機期オペレーション正本（層 B+ 採用時）

### 7.1 日次（DB 未到達）

```bash
uv run task analysis:probe-doctrine-forward-weeks
# p0_ready / w1_ready を確認 — artifacts/monitoring/doctrine_layer_a/forward_week_probe_latest.json
```

### 7.2 w22 到達時（P0）

```bash
WEEK_LABEL=2026w22 TEST_END=2026-05-31 WEEK_PROBE_START=2026-05-25 WEEK_PROBE_END=2026-05-31 \
  bash scripts/ops/p0a_w21_full_chain.sh 2>&1 | tee logs/p0a_w22_$(date +%Y%m%d).log
```

### 7.3 w23 到達時（層 A 開始 — Gate §A の起点）

```bash
bash scripts/run_doctrine_layer_a_weekly.sh 2026w23
uv run task analysis:export-doctrine-gate1-forward-evidence
```

### 7.4 任意（層 B+ — prod TOML 変更後の再監査）

```bash
# 例: kl_filter Prod GO 後の w10–w13 差分（出力は shadow 側のみ）
uv run task analysis:rerun-portfolio-audit-week -- \
  --week-label 2026w10 \
  --portfolio-config-path configs/portfolio/budget_profile_5000_180000.toml \
  --variant-label prod_post_p3_go \
  --no-sync-run-meta
```

---

## 8. タイムライン（改定後も不変）

| マイルストーン      | 最早               | 依存       |
| ------------------- | ------------------ | ---------- |
| P0 w22 全鎖         | w22 週末後         | `p0_ready` |
| 層 A W1 本実行      | 2026w23            | `w1_ready` |
| Gate 1 セッション B | w23 + w24 PASS     | 層 A 2 週  |
| Gate 4 / P5 D1-R1   | 層 A **4 週** PASS | 短縮不可   |

層 B+ 採用は**いずれの日付も前倒ししない**。合議準備時間と rollback リスク低減のみを狙う。

---

## 9. 可決条件・却下条件

### 9.1 可決（案 A）

- 三者合議で §10 #22 案 A 可決
- Plan §4.7.1a / §4.7.6 追記、runbook §0.8.4、checklist 1 行追記
- `doctrine_integration_s10_22_layer_b_plus_council_minutes_<yyyymmdd>.md` 起票

### 9.2 却下時

- 現行 §4.7.1 のみ運用（層 B+ は evidence 命名規則なしで暗黙継続可）
- 過去週 Gate 代用の再試行は **checklist 合議なしでは禁止**

---

## 10. 参照 evidence

| テーマ            | パス                                                                                                                                                                                            |
| ----------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| w19/w20 前倒し    | [amendment](../../docs/analysis/evidence/doctrine_integration_forward_week_amendment_20260525.md) / [revert](../../docs/analysis/evidence/doctrine_integration_forward_week_revert_20260525.md) |
| レーン1・2 消化   | [lane batch](../../docs/analysis/evidence/doctrine_integration_lane1_lane2_batch_20260528.md)                                                                                                   |
| Gate 延期可決     | [pending closure minutes](../../docs/analysis/evidence/doctrine_integration_pending_closure_council_minutes_20260528.md)                                                                        |
| P5 層 B gate 未達 | [adoption gate](../../docs/analysis/evidence/doctrine_integration_P5_stage2_adoption_gate_20260527.md)                                                                                          |
| forward プローブ  | `artifacts/monitoring/doctrine_layer_a/forward_week_probe_latest.json`                                                                                                                          |

---

## 11. 改訂履歴

| 日付       | 内容                                            |
| ---------- | ----------------------------------------------- |
| 2026-05-28 | §10 #22 可決 — 本改定案を Plan / runbook に反映 |
