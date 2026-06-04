# Doctrine Integration P17 — legacy UI コード削除 (AUD-11)

- removed_at: `2026-06-04`
- 前提: [legacy UI 運用方針](./doctrine_integration_P17_legacy_ui_ops_policy_20260527.md) §4 · Stage 4/5 完了 · PLAY 廃止済
- 正本 UI: `frontend/src/app/(operator)/`（URL `/` 根）

## 1. 実施内容

| 項目         | 変更                                                             |
| ------------ | ---------------------------------------------------------------- |
| 削除         | `frontend/src/app/legacy/`（一覧・監視・レース詳細・layout）     |
| 削除         | `frontend/src/components/race-list.tsx`（legacy 専用）           |
| リダイレクト | `next.config.ts` — `/legacy/*` → 正本 UI、`/monitoring` → `/dev` |
| middleware   | `/legacy/monitoring` 保護パスを除去                              |
| 監視         | `scripts/monitor_p17_stage5.sh` — `/legacy` 301 確認を追加       |

## 2. URL マッピング（削除後）

| 旧 URL                     | 新挙動                                |
| -------------------------- | ------------------------------------- |
| `/legacy`                  | **301** → `/races`                    |
| `/legacy/monitoring`       | **301** → `/dev`                      |
| `/legacy/race/:raceId`     | **301** → `/race/:raceId`             |
| `/legacy/:path*`（その他） | **301** → `/`                         |
| `/monitoring`              | **301** → `/dev`（legacy 経由を廃止） |

## 3. 削除しないもの（方針維持）

- `artifacts/legacy_single_race/` スナップショット
- 旧 `single-race-*` API の **410 Gone**
- `/v2/*` → `/` リダイレクト
- `/play/*` → `/` リダイレクト（PLAY 廃止）

## 4. ロールバック

legacy UI ソースの復元は **git revert** のみ。緊急時は Stage 4 タグ/コミットから `frontend/src/app/legacy/` を復旧し、本番正本を一時 `/legacy` に戻す（[運用方針](./doctrine_integration_P17_legacy_ui_ops_policy_20260527.md) §5 ロールバック手順）。

## 5. 改訂履歴

| 日付       | 内容                                                                                                                              |
| ---------- | --------------------------------------------------------------------------------------------------------------------------------- |
| 2026-06-04 | 初版 — AUD-11 完走                                                                                                                |
| 2026-06-04 | ドキュメント全同期 — `results-history` §6.33 · `execution-backlog` · `webui-guide` · checklist · runbook · `strategy-and-roadmap` |
