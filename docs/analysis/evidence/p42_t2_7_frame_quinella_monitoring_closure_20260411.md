# P4-2 T2-7: 枠連本番後の監査・証跡の取り扱い（閉鎖メモ）

## 1. 目的

`future-work-track.md` §4.2 の **T2-7** は、枠連重み本番反映**前後**の差分を **`docs/analysis/evidence/` に多週 shadow の個票として必須保存するか**を問うていた。

本メモは、**別紙の A/B 個票を置かなくても**、既存の週次・多週監査正本で **8 `BetType` 監査が継続できる**こと、および **節目要約の所在**を固定し、**T2-7 を完了（運用肩代わり）**とする。

## 2. 結論

1. **必須の追加証跡ファイルは設けない**。`results-history.md` **§6.3** に、枠連本番反映（**2026-04-11**・`w_frame_quinella` 等）と週次 JSON の補正 NaN 注意が既に要約されている。
2. **継続監査**は、週次 `mvp_weekly/<week>.json` の **`metrics_by_bet_type`** / **`no_bet_reason_distribution_by_bet_type`**（**`frame_quinella` キー**）および、必要時の **`run-weekly-shadow-batch`**（`operations-guide.md` **§3.6**）で行う。
3. **オフライン側**の券種別件数・ROI は、`portfolio_optimizer` 完了 trial の user*attr（`{window}\_n_bets*{bet_type}` 等）でも追える（T2-4b）。

## 3. 参照正本

| 内容           | 正本                                                                                         |
| -------------- | -------------------------------------------------------------------------------------------- |
| 多週 shadow    | `docs/guide/operations-guide.md` §3.6、`execution-backlog.md`（多週既定・候補判定の記述）    |
| 週次成果物     | `mvp_weekly/*.json` のスキーマは `api-and-data-contract.md` および週次パイプライン出力に従う |
| 枠連契約・重み | `docs/spec/api-and-data-contract.md` §5.3 / §5.3.2                                           |

## 4. 改訂履歴

| 日付       | 内容                                      |
| ---------- | ----------------------------------------- |
| 2026-04-11 | 初版（T2-7 を運用正本で閉鎖する旨を記録） |
