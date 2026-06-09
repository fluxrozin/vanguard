# Doctrine Integration P17 — Stage 5 観察 kickoff — 2026-05-27

## 概要

Plan §5.17 Stage 5 / runbook §17 Stage 5 に基づく **新 PRO mode 統計の forward 観察**を開始する。PR #6 マージ（Stage 4 完了）後、本番再デプロイから **1 観察週** を計測し、Gate 4 前提の「新統計 forward 観察体制確立」を証跡化する。

## 前提

- [x] Stage 4 PR #6 が `main` にマージ済 — **Merge** @ `9711d3f`（2026-05-27）
- [x] Stage 3 UX review PASS — [P17_ux_review_20260526.md](P17_ux_review_20260526.md)
- [x] 運用方針（選択肢 A）確定 — [legacy UI 運用方針](doctrine_integration_P17_legacy_ui_ops_policy_20260527.md)
- [x] 本番再デプロイ完了（`https://keiba-lab.com` — push + `docker compose up --build -d`）
- [x] 手動スモーク PASS — [smoke 証跡](doctrine_integration_P17_stage5_smoke_20260527.md) / 運用方針 §5

## 観察期間

| 項目         | 値                                                                              |
| ------------ | ------------------------------------------------------------------------------- |
| 観察開始     | **2026-05-27**（Stage 4 マージ日）                                              |
| 観察終了目安 | **2026-06-03**（1 週間）または最初の PRO 週次集計完了週                         |
| 対象週ラベル | 最初の forward 週次は **2026w23**（W1=2026-06-01）と重なる可能性あり            |
| Gate 4 射程  | 新統計での採用ゲート PASS/FAIL **確定は次クォーター持ち越し**（Plan §5.17.6.3） |

## 日常運用の正本

| 用途     | URL                         |
| -------- | --------------------------- |
| 本格運用 | **`/pro`**                  |
| 遊び     | **`/play`**                 |
| 旧 UI    | **`/legacy`**（参照用のみ） |
| 使わない | 旧 `single_race_opt` REST   |

## Stage 5 完了条件（runbook §17.4 / 運用方針 §4.1）

| #   | 条件                                                | 確認方法                                             | 状態                                                                                                                                                                                       |
| --- | --------------------------------------------------- | ---------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| 1   | PR #6 マージ・本番再デプロイ                        | `main` + `https://keiba-lab.com` デプロイ            | [x]                                                                                                                                                                                        |
| 2   | 新 PRO 統計 **1 週分**蓄積（n_bets ≥ 50・PRO のみ） | `artifacts/monitoring/mvp_weekly/<week>.json`        | [ ]                                                                                                                                                                                        |
| 3   | PLAY mode 混入ゼロ                                  | 週次 JSON + `pro_mode_stats_filter` 単体テスト       | [ ]                                                                                                                                                                                        |
| 4   | 旧 `single-race-*` API アクセスゼロ（410 のみ）     | API アクセスログ + 挙動確認                          | [x] 挙動 **410 確認済**（[prod verify](doctrine_integration_P17_prod_legacy_410_verify_20260527.md)・[smoke](doctrine_integration_P17_stage5_smoke_20260527.md)）／[ ] 観察週ログ **0 件** |
| 5   | `/legacy` アクセス実質ゼロ                          | フロントアクセスログ（削除 GO 前提・追加 1〜2 週可） | [ ]                                                                                                                                                                                        |
| 6   | `/pro`・`/play` でロールバック要因なし              | 運用者確認（§5 スモーク PASS）                       | [x]                                                                                                                                                                                        |
| 7   | Gate 4 議事録に新統計採用ゲート持ち越しを明記       | Gate 4 evidence 起票時                               | [ ]                                                                                                                                                                                        |

## 手動スモーク（デプロイ直後）

- [x] **2026-05-27 PASS** — ローカル Docker + 本番 `https://keiba-lab.com` — [smoke 証跡](doctrine_integration_P17_stage5_smoke_20260527.md)

運用方針証跡 [§5](doctrine_integration_P17_legacy_ui_ops_policy_20260527.md#5-手動確認チェックリストpr-6-マージ本番デプロイ後) を正本とする。

```bash
# 410 確認
curl -s -o /dev/null -w "%{http_code}" http://127.0.0.1:8000/api/predictions/single-race-options
# 期待: 410
```

## 週次確認コマンド（観察週終了時）

```bash
# PRO 集計から PLAY 除外の単体テスト + legacy 410 + forward probe（一括）
uv run task analysis:monitor-p17-stage5

# 個別実行
uv run pytest tests/unit/services/test_play_session_isolation.py -v
uv run task analysis:probe-doctrine-forward-weeks
```

**PLAY 混入チェック**: 週次 JSON 内の bet 行に `session_mode: "play"` が含まれていないこと。`mvp_weekly_summary.py` は `exclude_play_from_mvp_weekly_bet_rows` で除外済みである。

## ログ監視（観察週中）

| 対象                                 | 期待                                   | 2026-05-27 状態                                 |
| ------------------------------------ | -------------------------------------- | ----------------------------------------------- |
| `GET /api/predictions/single-race-*` | **410 のみ**（クライアント再試行なし） | 自動集約 **未設定**（手動 curl / 本番ログ確認） |
| `/legacy/*` フロント                 | 実質ゼロ（自分以外のアクセスなし）     | 自動集約 **未設定**                             |
| `POST .../predict`                   | `session_mode=pro` / `play` が意図通り | アプリログ structlog のみ                       |

### 2026-05-27 プローブ更新（第 2 弾）

| 確認                                                                        | 結果                                                                                                                                               |
| --------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------- |
| `uv run pytest tests/unit/services/test_play_session_isolation.py -v`       | **2 passed**                                                                                                                                       |
| `uv run task analysis:probe-doctrine-forward-weeks`                         | w23–w26 **0 行**（forward 未到達）                                                                                                                 |
| `scripts/monitor_p17_stage5.sh` / `uv run task analysis:monitor-p17-stage5` | 新設 — legacy 410 + PLAY 隔離 + forward probe を一括実行                                                                                           |
| ローカル Docker `monitor-p17-stage5`（2026-05-27T17:45）                    | legacy **410×2**・`/pro` `/play` `/legacy` **200**・PLAY pytest **2 passed** — [monitor 証跡](doctrine_integration_P17_stage5_monitor_20260527.md) |
| forward probe JSON                                                          | `artifacts/monitoring/doctrine_layer_a/forward_week_probe_latest.json` 更新済                                                                      |
| Docker/API 410・legacy ログ                                                 | 専用ダッシュボード未構築 — 手動 curl + 週次 JSON + monitor スクリプトで代替継続                                                                    |
| `run_doctrine_layer_a_weekly.sh`                                            | forward 週未到達のため **未実行**（w22/w23 とも DB 0 行）                                                                                          |

**所見**: 専用ログ監視ダッシュボード・アラートは未構築。Stage 5 観察期は [運用方針 §5](doctrine_integration_P17_legacy_ui_ops_policy_20260527.md) の手動スモーク + `monitor_p17_stage5.sh` + 週次 JSON 確認で代替する。forward 週（2026w23）到達後に `mvp_weekly_summary` で PLAY 混入を再確認する。

## Stage 5 完了後のアクション

1. 本書の完了条件をすべて `[x]` に更新し、**Stage 5 完了 evidence**（`doctrine_integration_P17_stage5_complete_<yyyymmdd>.md`）を起票する
2. checklist §1 P17 を **✅ 完了**、§3.4.1 P17 Stage 5 を `[x]` に更新する
3. レガシー UI 削除は **別 PR** — 運用方針 §4 GO 条件を合議で確認（即時削除しない）
4. Gate 4 通過判定時に「新統計採用ゲートは次クォーター持ち越し」を議事録に明記する

## 定期監視ログ（2026-05-27）

| タスク                                  | 結果                                    |
| --------------------------------------- | --------------------------------------- |
| `analysis:monitor-p17-stage5`           | PLAY 分離テスト 2 PASS                  |
| `analysis:probe-doctrine-forward-weeks` | w23–w26 **DB 0 行**（`w1_ready=false`） |
| `analysis:probe-p6-skip-races`          | `any_skip=false`                        |
| 層 A weekly                             | **未実行**（forward 週未到達）          |

正本 JSON: `artifacts/monitoring/doctrine_layer_a/forward_week_probe_latest.json`

### 2026-05-27 観測表（monitor / prod verify / 本バッチ）

| 確認項目                        | 2026-05-27T17:45（Docker 起動） | 本番 prod verify        | 本バッチ T19:13（Docker 停止） |
| ------------------------------- | ------------------------------- | ----------------------- | ------------------------------ |
| legacy API HTTP                 | **410×2**                       | **410**（認証後 smoke） | **000**（未起動）              |
| `/pro` `/play` `/legacy`        | **200×3**                       | 手動 smoke PASS         | **000**                        |
| PLAY 隔離 pytest                | **2 passed**                    | —                       | **8 passed**（P10+PLAY 同梱）  |
| forward probe `w1_ready`        | false                           | —                       | false                          |
| P6 `any_skip`                   | false                           | —                       | false                          |
| 新 PRO 週次 JSON（#2）          | w23 未到達                      | —                       | w23 未到達                     |
| 本番旧 API アクセスログ 0（#4） | 手動 curl のみ                  | CF 302（未認証想定内）  | 未集約                         |

**所見**: HTTP 監視は Docker 起動時に [monitor 証跡](doctrine_integration_P17_stage5_monitor_20260527.md) で **410/200 PASS** 済。本番 legacy **410** は [prod verify](doctrine_integration_P17_prod_legacy_410_verify_20260527.md) で確認済。統計 1 週蓄積（#2）とアクセスログ自動集約（#4/#5）は **forward 週到達後**に再評価する。

## 参照

- [Stage 4 証跡](doctrine_integration_P17_stage4_release_20260527.md)
- [legacy UI 運用方針](doctrine_integration_P17_legacy_ui_ops_policy_20260527.md)
- [operations-guide.md §5.2.0.3–§5.2.0.4](../../guide/operations-guide.md#5203-p17-stage-4-以降の-web-ui-運用)
- [doctrine-integration-checklist.md](../../history/plans/doctrine-integration/doctrine-integration-checklist.md) §3.4.1 / §5.14 / §5.16c
