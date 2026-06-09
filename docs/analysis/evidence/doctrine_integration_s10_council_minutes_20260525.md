# Doctrine Integration §10 第 1 回合議 議事録 — 2026-05-25

## 出席（三者合議）

| 役割         | 判定 |
| ------------ | ---- |
| 運用責任者   | 承認 |
| モデル責任者 | 承認 |
| 思想責任者   | 承認 |

**前提資料**: [doctrine_integration_s10_council_brief_20260525.md](./doctrine_integration_s10_council_brief_20260525.md)

---

## P0 決議

### #1 命名統一 — **可決**

Vanguard 正本命名は **Stage1 / Meta / Portfolio** とする。Doctrine 資料の Track A/B/C は翻訳表でのみ使用し、コード・運用ドキュメント・UI では使用しない。Track D（新馬独立モジュール）は不採用を再確認する。

**正本反映**: `docs/README.md` §7、`docs/history/plans/doctrine-integration/doctrine-integration-checklist.md` §4.1

### #2 Zone 境界・DOCTRINE_BOUNDS — **可決**

| 項目                   | 決議                                                                                                       |
| ---------------------- | ---------------------------------------------------------------------------------------------------------- |
| Zone 境界              | **0.25 / 0.60** を確定（Vol.II 思想値）                                                                    |
| `zone_share_min/max`   | 現行 `PortfolioParams` 既定を維持（A:0.10–0.40, B:0.30–0.70, C:0.00–0.20）                                 |
| 観測期（Gate 1〜2）    | `zone_filter_enabled=False` の間、`zone_share_within_anchor=false` は**警報のみ**。Gate 不通過理由にしない |
| `theta_high` / `gamma` | **P3 着手まで据置**（0.10 / 2.0）                                                                          |
| `DOCTRINE_BOUNDS`      | `portfolio_optimizer.py` 現行値を確定                                                                      |
| 四半期調整             | walk-forward 集計に応じ ±0.05 単位で見直し（§8.2 可変条件）                                                |

**正本反映**: `docs/guide/operations-guide.md` §4.3.2、`docs/history/plans/doctrine-integration/doctrine-integration-checklist.md` §4.2

### #3 bankroll 更新ルール — **可決**

`operations-guide.md` §4.3.1 を bankroll 正本とする。絶対上限 2.0× のハードキャップは**四半期合議**で再検討する。

**正本反映**: §4.3.1 に合議確定注記、`docs/history/plans/doctrine-integration/doctrine-integration-checklist.md` §4.3

### #9 中止判定の主体 — **可決（修正可決）**

- 各 Gate（1〜4）は **三者合議**で通過判定する
- **3 Gate 連続不通過**で Doctrine Integration ロードマップ全体の中止を検討する（Plan 原文「4 Gate 全敗」より運用可能な閾値に修正）
- 中止検討時は `docs/analysis/evidence/doctrine_integration_gate<N>_fail_<yyyymmdd>.md` を起票する

**正本反映**: `docs/guide/operations-guide.md` §4.3.3、`docs/history/plans/doctrine-integration/doctrine-integration-checklist.md` §4.9

---

## P1 暫定決議（異論なし）

| #   | 結論                                                                      |
| --- | ------------------------------------------------------------------------- |
| 4   | Defense/Core/Satellite Enum 追加は**保留**                                |
| 5   | PAT Pure Function は**準備のみ**、本番接続は実発注解凍まで禁止            |
| 6   | 調教タイム iii・iv は**導入しない**                                       |
| 7   | A2 棄却項目は **P5-1 完了まで凍結**                                       |
| 8   | 純粋関数モジュール共有（`zone.py` 実装済みを前例）                        |
| 12  | Hard α=0.20 で ROI 低下時は**思想改訂**（Tenet iv）。W13 最終決闘で再確認 |
| 14  | UX 理由ラベル 1:1 対応・**上書き機能なし**（W5 までに文言確定）           |

---

## 延期

| #   | 再開                                                   |
| --- | ------------------------------------------------------ |
| 10  | Gate 2 通過後の四半期合議                              |
| 11  | 四半期常設議題（P12 装置化と並走）                     |
| 13  | 2026 Q3 四半期（`quarter_2026q3_present_position.md`） |
| 15  | Gate 2 前 WF 集計                                      |

---

## フォローアップ（未了）

- [x] `bankroll_log.jsonl` 更新スクリプト — `uv run task analysis:update-kelly-bankroll`
- [x] `feature-selection-protocol.md` §6.1 に #7 凍結条件追記
- [x] Gate 2 前 zone_share WF 集計 — [P2 zone_share WF](./doctrine_integration_P2_zone_share_wf_20260525.md)
- [ ] Gate 2 前: anchor 四半期調整の再合議
