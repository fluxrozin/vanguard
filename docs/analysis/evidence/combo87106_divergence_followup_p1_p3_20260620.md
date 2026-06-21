# COMBO 乖離調査フォロー — P1–P3 — 2026-06-20

## 要点

- **P1 ✅**: promoted L1 OOF の **再生成前バックアップ**を task 化した。
- **P2 ✅**: materialize は **`pred_proba` 列優先**に変更。baseline **229.5%** に回復（R6）。
- **P3 ✅**: COMBO 月次観測の **判定正本**を再生成 OOF baseline 比へ切替。U1 **222.6%** は **歴史参照**に格下げ。

関連: [乖離調査](./combo87106_round4_round5_divergence_investigation_20260620.md) · [P2 closure](./materialize_t6_pro_quint_score_column_closure_20260620.md) · [R6](./combo87106_observation_20260620_round6.md)

---

## P1 — OOF バックアップ運用

| 項目       | 内容                                                           |
| ---------- | -------------------------------------------------------------- |
| モジュール | `src/vanguard/analysis/promoted_l1_oof_backup.py`              |
| CLI        | `scripts/backup_promoted_l1_oof.py`                            |
| task       | `uv run task analysis:backup-promoted-l1-oof`                  |
| 運用手順   | [`operations-guide.md` §5.11](../../guide/operations-guide.md) |

**初回バックアップ**: `artifacts/backups/promoted_l1_oof/20260620T135700Z/`（5 CSV + manifest · reason=`post_round5_regen_canonical`）

---

## P2 — materialize 列選択（完了）

- 決定 · 実装: [`materialize_t6_pro_quint_score_column_closure_20260620.md`](./materialize_t6_pro_quint_score_column_closure_20260620.md)
- baseline **229.5%** に回復（round 6）。COMBO **0 件**は overlay 側の残課題

---

## P3 — 観測正本切替

| 変更                        | 内容                                                                         |
| --------------------------- | ---------------------------------------------------------------------------- |
| `combo87106_observation.py` | `reference_mode=regenerated_oof_baseline` · 判定=baseline 比 ±5pp + n_bets>0 |
| U1 222.6%                   | `histor_u1_historical_roi_pct` — **判定に不使用**                            |
| backlog                     | `execution-backlog.md` COMBO 行 · Shadow スタック説明を更新                  |

**round 5 は REVIEW_REQUIRED 維持**（n_bets=0 · 再生成 OOF 上でも COMBO 未再現）。

**round 6（P2 後）**: baseline **229.5%** · COMBO **0 件 · REVIEW_REQUIRED 維持** — [R6](./combo87106_observation_20260620_round6.md)

---

## 更新履歴

| 日付       | 内容                   |
| ---------- | ---------------------- |
| 2026-06-20 | P1·P3 完走 · P2 起票   |
| 2026-06-20 | P2 実装 · round 6 検証 |
