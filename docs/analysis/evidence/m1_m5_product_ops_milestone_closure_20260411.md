# M1〜M3・M5 プロダクトマイルストーン完了（2026-04-11）

> 証跡区分: 運用計画（`strategy-and-roadmap.md` / `operations-guide.md` §7 との同期）  
> 正本キュー: `docs/guide/execution-backlog.md`（週次 P0・P1）

## 1. 目的

「プロダクト・継続義務」として掲げていた **M1（単勝 soft monitor）**、**M2（最低券種セット監査）**、**M3（連系 + API 8 券種）**、**M5（Web UI 運用導線）**について、**設計・実装・文書上のマイルストーンを完了**とし、以降は **週次運用（P0）と変更時の文書同期（T3-5）**に委ねる根拠を固定する。

## 2. 用語

- **マイルストーン完了**: 当該フェーズの受入条件（O1〜O3・O5）を満たし、追加の単発プロジェクトタスクとして追う必要がない状態とする。
- **運用継続**: `recommended_action` 監査、ローリング指標、新週パイプライン等は **完了しない**。`execution-backlog.md` の P0 / P1 に従う。

## 3. M1（O1）— 単勝運用安定化

| 判定項目                     | 根拠                                                                                                                               |
| ---------------------------- | ---------------------------------------------------------------------------------------------------------------------------------- |
| hard gate 撤回・soft monitor | `operations-guide.md` §7.1 O1、`strategy-and-roadmap.md` 現在地サマリ                                                              |
| seed 頑健性                  | O1 記載の T67 主系・5 seed `STABLE`（成果物パスは `operations-guide.md` §7.1 を正本とする）                                        |
| 週次でのローリング監視       | `mvp_weekly` / `GET /api/monitoring/weekly/*`・フロント `frontend/src/app/monitoring/page.tsx`（ローリング安定性カード）で閲覧可能 |

**結論**: マイルストーン完了。継続は P0・週次 JSON の soft monitor 確認。

## 4. M2（O2）— 最低券種セット（win / show / wide）

| 判定項目                 | 根拠                                                                                                         |
| ------------------------ | ------------------------------------------------------------------------------------------------------------ |
| 同一監査方式・週次組込み | `operations-guide.md` §7.1 O2                                                                                |
| 券種別 no-bet の可観測性 | `webui-guide.md` §3.2・§5.2。`frontend/src/components/prediction-result-card.tsx` における見送り・券種別表示 |

**結論**: マイルストーン完了。継続は週次記録テンプレ（`operations-guide.md` §7.2）と P0。

## 5. M3（O3）— 連系 + API 8 券種

| 判定項目                      | 根拠                                                                                              |
| ----------------------------- | ------------------------------------------------------------------------------------------------- |
| 8 `BetType`（枠連含む）       | `api-and-data-contract.md` §5.3、`best_portfolio_config.toml` の `w_frame_quinella`（2026-04-11） |
| EV ゲート・DD 帯              | `strategy-and-roadmap.md` North Star・`p42_t2_6b_adoption_gate_numeric_closure_20260411.md`       |
| 各新週の `recommended_action` | `execution-backlog.md` 運用ポリシー（未到達週の空監査は不要）                                     |

**結論**: マイルストーン完了。継続は **各新週到達後の P0-A**。

## 6. M5（O5）— Web UI 完全運用化

`operations-guide.md` §7.3 の **O5 完了**（UI 主導で運用導線が閉じること）を、次の境界で満たすとする。

1. **日次・レース単位の運用導線**（予測・再実行・履歴・ジョブ復元）は UI で完結する。
2. **週次パイプライン**（メタ再学習・補正・`mvp_weekly` 更新）は **CLI 正本**とし、UI から起動しない（`webui-guide.md` §7.8）。`/monitoring` は **週次成果物の閲覧・コマンドコピー**で CLI と接続する。

### 6.1 `webui-guide.md` §7.6 DoD 対応

| DoD                                              | 実装・文書根拠                                                                                                        |
| ------------------------------------------------ | --------------------------------------------------------------------------------------------------------------------- |
| ユーザーフロー 5 ステップを UI で完走            | `webui-guide.md` §7.1。`frontend/src/app/page.tsx`・`race/[raceId]/page.tsx`（日付→レース→詳細→refresh/predict→結果） |
| 更新失敗時フォールバック                         | `race/[raceId]/page.tsx` のエラーハンドリング・`getErrorMessage`、`webui-guide.md` §7.5                               |
| ジョブ状態復元                                   | `fetchJobStatus`、`prediction-job.ts`（`job_id` の localStorage）、`webui-guide.md` §7.2・§7.4                        |
| API 契約と UI 型の一致                           | `frontend/src/lib/types.generated.ts` と OpenAPI 同期（`webui-guide.md` §4.2）                                        |
| 監査表示（no-bet・strategy・realtime ML 診断等） | `prediction-result-card.tsx`、`webui-guide.md` §3.2・§7.5                                                             |
| 運用ダッシュボード（週次 progress / latest）     | `frontend/src/app/monitoring/page.tsx`、`GET /api/monitoring/weekly/*`（`webui-guide.md` §4.1 項 10）                 |

**結論**: M5 の**マイルストーン完了**（O5）。継続は UI/API 変更時の `webui-guide.md` §6 同時更新と、本番デプロイ後の smoke。

## 7. T3-5（P4-3 横断）— 「完了」とはしない

**T3-5** はワンショット完了型ではない。**券種・指標・停止条件・ポートフォリオ重み**等に触れる変更のたびに、`strategy-and-roadmap.md` の正本同期ルールに従い関連 spec を更新する**継続義務**である（`future-work-track.md` §5.3・`m6_followup_closure_20260410.md` §3）。

本証跡は T3-5 をクローズしない。変更 PR のチェックリストとして §3 を参照する。

## 8. 同期先（編集済み正本）

- `docs/guide/strategy-and-roadmap.md`（M1〜M3・M5 のフェーズ見出し）
- `docs/guide/operations-guide.md`（§7.1 O5 追補・§7.3.1）
- `docs/guide/execution-backlog.md`（現在地サマリ）
- `docs/spec/webui-guide.md`（§7.6 への証跡リンク）
