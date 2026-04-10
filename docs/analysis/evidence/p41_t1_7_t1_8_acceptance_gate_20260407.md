# P4-1 T1-7 / T1-8: 多モデル週次受入ゲートの接続（証跡）

## 1. 目的

- **T1-7**: P2-4 StepE と同系の週次監査（`recommended_action`・`n_bets` 急減・ドリフト等）を、**既存 CLI** に明示的に接続する。
- **T1-8**: 採用するテンプレ・正本パスを 1 枚に固定する（本書）。

## 2. 接続先（実装正本）

| 要素           | パス                                                 |
| -------------- | ---------------------------------------------------- |
| ヘルスチェック | `scripts/check_weekly_operation_status.py`           |
| タスク名       | `uv run task analysis:check-weekly-operation-status` |
| 入力（既定）   | `artifacts/monitoring/mvp_weekly/progress.json`      |
| 運用手順の説明 | `docs/guide/operations-guide.md` **§3.8**            |

## 3. P2-4 StepE との対応（要約）

| StepE で見ていた観点                | `check_weekly_operation_status` 側                                     |
| ----------------------------------- | ---------------------------------------------------------------------- |
| `recommended_action` の `stop` 再発 | `recommended_action_allowed`・`rollback_not_streak`                    |
| 採択件数の枯れ                      | `n_bets_not_too_low`（中央値比、**既定比率 0.5**）                     |
| 校正・確率のずれ                    | `cf_drift_*`・`drift_*`（`mvp_weekly` の `drift_monitoring` がある週） |

複数週の primary / shadow 比較レポートは **§3.6** の `run-weekly-shadow-batch` 出力（`summary.md` 等）を正とする。

## 4. 本番推論（T1-6）との順序

週次ゲートを満たしたあと、API へ多モデルバンドルを載せる場合は **§5.1.4（B-2）** および `stage1_tree_ensemble.json` の有無を別途確認する（**`ranking_aux` オン時はツリー blend バンドルが出ない**制約は `future-work-track.md` §3.2 項 6 のとおり）。

## 5. 重み探索・却下理由（T1-8 補足・正本の分割）

- **StepD/E・`w=0.98` 候補・`blend` 件数不足などの数値ログ**: `docs/guide/execution-backlog.md` の「P2-4 → P4-1 継承」節が正本である。
- 本書は **T1-7（受入ゲートの CLI 接続）**の証跡として残し、上記とあわせて T1-8 の「実験 1 枚」要件を満たす（同一トピックを二重に書かない）。

## 6. 状態

- **2026-04-07**: 運用ガイド §3.8 追記および本証跡で **T1-7 / T1-8 を文書上完了**とする（新規スクリプトは追加しない）。
