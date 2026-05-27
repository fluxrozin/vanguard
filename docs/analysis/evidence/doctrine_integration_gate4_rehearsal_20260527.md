# Doctrine Integration Gate 4 層 B リハーサル — skeleton — 2026-05-27

## 概要

Plan §4.7 / runbook §0.8.2 に基づく Gate 4 前 **層 B リハーサル**の骨格である。P5 Stage 2/3・P14・P17 Stage 5 の現状と **forward 待ちブロッカー**を記録する。本証跡は Gate 正式判定（層 A）の **前提条件** であり、Gate 通過の **代替** ではない。

**2026-05-27 即時プローブ**（本バッチ）:

```json
{
  "db_ready_count": 0,
  "first_db_ready_week": null,
  "w1_ready": false
}
```

| 監視                          | 結果                                              |
| ----------------------------- | ------------------------------------------------- |
| `docker compose ps`           | **全サービス停止** — API/Frontend 未起動          |
| `analysis:monitor-p17-stage5` | **スキップ**（HTTP **000** — 本バッチでは未実行） |
| 層 A weekly                   | **未実行**（forward 週未到達）                    |

正本 JSON: `artifacts/monitoring/doctrine_layer_a/forward_week_probe_latest.json`

## 規律遵守

| 項目                   | 結果                                                               |
| ---------------------- | ------------------------------------------------------------------ |
| `progress.json` 非更新 | ✅ 本 skeleton は replay 未実行 — 将来 run も `--no-sync-run-meta` |
| 層 B / 層 A 分離       | ✅ 本ファイルは `*_rehearsal_*` 命名                               |

## Phase ステータス（Gate 4 射程）

| Phase / Stage     | 層 B 期待                    | 現状       | 証跡                                                                                                    |
| ----------------- | ---------------------------- | ---------- | ------------------------------------------------------------------------------------------------------- |
| P5 Stage 2 Shadow | 4 段階閾値スイープ           | **未着手** | [P5 prep](./doctrine_integration_P5_prep_20260527.md) — P3 Prod GO 待ち                                 |
| P5 Stage 3 本番   | 層 A **連続4週**（短縮不可） | **未着手** | prod `decision_score_threshold=0`                                                                       |
| P4 Hard α=0.20    | ROI 非悪化                   | **未着手** | Gate 3 通過後                                                                                           |
| P14 Plackett-Luce | joint_distribution replay    | **未着手** | コード ❌（checklist §1）                                                                               |
| P17 Stage 5 観察  | 新 PRO 統計 1 週 + PLAY 隔離 | **進行中** | [kickoff](./doctrine_integration_P17_stage5_kickoff_20260527.md)                                        |
| P17 legacy 410    | 旧 API 410 のみ              | **PASS**   | [prod verify](./doctrine_integration_P17_prod_legacy_410_verify_20260527.md)（本番 smoke）              |
| P17 HTTP 監視     | 410 + `/pro` `/play` 200     | **部分**   | Docker 起動時 [monitor](./doctrine_integration_P17_stage5_monitor_20260527.md) で PASS 済；本日 **000** |

## ストラタ別結果（runbook §0.8.2）— 未実行 / DEFERRED

Gate 4 層 B 一括 replay（P5 Shadow / P14 PL）は **P5 Stage 2 配線 + P14 実装**完了後に実施する。

| ストラタ | 参考週  | 対象 Phase      | 状態       | 判定     |
| -------- | ------- | --------------- | ---------- | -------- |
| 早期     | w06–w08 | P5 Stage 2 準備 | 未実行     | DEFERRED |
| 中期     | w10–w13 | P5 Shadow 4 週  | 未着手     | DEFERRED |
| 後期     | w18–w20 | P14 PL 効果     | P14 未実装 | **FAIL** |

## 全体判定（runbook §0.8.2 PASS/FAIL 表）

| ストラタ / 項目   | 状態     | 備考                            |
| ----------------- | -------- | ------------------------------- |
| early             | DEFERRED | P5 Stage 2 未着手               |
| mid               | DEFERRED | Shadow 4 週未                   |
| late              | **FAIL** | P14 未実装                      |
| P17 Stage 5 HTTP  | **部分** | prod 410 OK / 本日 monitor 000  |
| P17 PRO 統計 1 週 | **FAIL** | w23 DB 未到達                   |
| 層 A forward 4 週 | **FAIL** | `w1_ready=false`                |
| **合計**          | **FAIL** | forward 待ち — 正式 Gate 4 不可 |

## ブロッカー（forward wait）

1. **DB 出走未到達**: w23–w26 が 0 行 — `run_doctrine_layer_a_weekly.sh` 未実行
2. **P5 Stage 2/3**: Gate 3 正式未通過 + P3 Prod GO 待ち
3. **P14**: 実装未着手
4. **P17 Stage 5 #2/#4/#5**: 新 PRO 週次 JSON・本番アクセスログ集約は forward 週到達後
5. **新統計採用ゲート**: Gate 4 議事録で次クォーター持ち越し（Plan §5.17.6.3）

## 次アクション（層 B）

1. [x] P5 Stage 2 Shadow スクリプト草案 — [draft](./doctrine_integration_P5_stage2_shadow_sweep_draft_20260527.md)（実行は P3 Prod GO 後）
2. [x] P14 実装着手判定（層 B 準備）— [readiness](./doctrine_integration_P14_readiness_20260527.md)（`plackett_luce.py` 抽出は条件付き GO）
3. [ ] forward 週到達後: `analysis:monitor-p17-stage5` 週次 + `mvp_weekly_summary`
4. [ ] 本 skeleton を replay 完了後に PASS/FAIL 表を更新し Gate 4 正式 evidence へ分離

## 参照

- [doctrine-integration-checklist.md](../../../work/plan/doctrine-integration-checklist.md) §3.4 / §3.4.1
- [P17 Stage 5 kickoff](./doctrine_integration_P17_stage5_kickoff_20260527.md)
- [gate3 rehearsal 20260527](./doctrine_integration_gate3_rehearsal_20260527.md)
