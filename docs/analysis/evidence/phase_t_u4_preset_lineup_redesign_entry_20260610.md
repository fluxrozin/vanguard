# Phase T U4 — プリセットラインアップ再設計起票

## 要点

- **この文書の目的**: 五プリセット監査を踏まえ、標準＋3戦術への再編と期間分割を起票する。
- **読者が取る判断**: U3 棚上げ方針は閉じる。U4 を主レーンとして実装・検証に進む。
- **いま関係あること**: DB 実データは 2026-06-07 まで到着済み。先に **v2c OOF を 2026-06-07 まで延伸** する。調整は検証窓のみ。

- generated_at: `2026-06-10`
- status: **`active`**
- supersedes: **U3** (`shelved_on_demand` → **`superseded_by_u4`**)
- experiment_id: `phase_t_u4_preset_lineup_redesign`

## 1. 背景

| 項目 | 内容 |
| --- | --- |
| 監査正本 | [`20260610_five_presets_performance_audit_fpa001`](../../review/20260610_five_presets_performance_audit_fpa001/review.md) |
| 監査判定 | `continue_review`（性能監査。採用テストではない） |
| U1/U2 | 保守 v1 · 分散 v1 は **2026-06-10 適用済み** |
| U3 | 標準維持・積極/勝負棚上げ — **本起票で方針変更** |

**監査からの主要所見（設計材料窓・汚染済み）**

- モデル層（v2c 正本 OOF）は据え置きでよい（Race-wise AUC 約 0.833）。
- 標準 ROI 127.7% は **reopt 同窓の上限値**（イン・サンプル）。
- 保守は実用不可（13 レース）。分散 460% は母数 12 点で参考値。
- 勝負・標準は全体黒字だが **2026 年 1〜2 月** で大きく悪化（実質 2 ヶ月・97 買い目）。
- 10〜20 倍帯は複数プリセットで一貫黒字（合計 550 点超）。

## 2. 目標ラインアップ（2026-06-10 更新）

**本線**: **標準 + 集中 + 守備**（中穴は本線外）

| UI ラベル | key | ステータス | 母体・備考 |
| --- | --- | --- | --- |
| 標準 | `standard` | `keep_with_limited_ab` | 維持。ワイド除外 AB のみ静的修正候補 |
| 集中 | `focus` | **`closed` · `focus_equals_gamble_v1`** | [focus v3.1 クローズ](./phase_t_u4_focus_design_v31_20260610.md) — 参戦率40%前後を意図的に受容 |
| 守備 | `defensive` | `later_design_target` | 現行「保守 U1 後」(`conservative`) の後継 · ゼロベース設計は未着手 |
| 中穴 | `mid_range` | `research_hold_drop_from_main_lineup` | [プール分析](./phase_t_u4_mid_range_pool_analysis_redo_20260610.md) — キル基準不合格 |

**本番ラインアップから除外**

| 旧 key | 扱い |
| --- | --- |
| `aggressive`（積極） | 分析素材のみ |
| `gamble`（勝負） | `focus` へ改名継承（`focus_equals_gamble_v1`） |
| `diversify` | `mid_range` 研究保留。本線外 |
| `conservative` | `defensive` へ再設計予定 |

## 3. モデル固定

| 項目 | 値 |
| --- | --- |
| model_id | `v2c_baseline` |
| model_version | `t5_ft_pure_ext_a_snapshot_ablation_baseline_top2_calibrated_v2c` |
| calibrator_id | `bet_type_calibrators_v2c` |
| 方針 | **L1 再学習・昇格は U4 スコープ外**。買い方・ゲート・券種・オッズ帯のみ変更 |

## 4. 期間分割（正本）

| 用途 | 期間 | 母数目安 | ルール |
| --- | --- | ---: | --- |
| 設計材料（汚染済み） | 2025-01-01〜2026-02-28 | 4013 | 再設計・失敗解剖。標準 reopt 同窓。数値は上限値として読む |
| 追加開発確認窓 | 2026-03-01〜2026-04-30 | 約 564 | v2c OOF 延伸後 · アブレーション **1 ラウンド** まで |
| 封印窓 | 2026-05-01〜2026-06-07 | 約 384 | 候補固定後に **1 回だけ** 開封 |

### 4.1 実データと OOF の区別（重要）

監査 `fpa001` の `data_gap_after` は **DB 欠損ではない**。v2c OOF CSV の終端が 2026-02-28 だったことを指す。

| 層 | 終端（2026-06-10 時点） | 6/7 まで？ |
| --- | --- | --- |
| DB（出走・結果） | **2026-06-07** | **到着済み** — 2026w23 · 687 行 · `db_ready=true` |
| 決済・週次 P0 | **2026-06-07**（週定義） | **到着済み** — 開催日 6/6・6/7 |
| v2c OOF 正本 | **2026-06-07** | **延伸済** — [U4 OOF 延伸 evidence](./phase_t_u4_v2c_oof_extension_20260610.md) |
| t6 OOF（参考） | 2026-05-31 | 6 月はパイプライン未生成（v2c 延伸の代替にはしない） |

**封印窓の母数内訳（DB 到着済み · t6 母数参考）**

| スライス | レース数目安 | 備考 |
| --- | ---: | --- |
| 2026-05 | 336 | 5 月通算 |
| 2026-06-06〜06-07 | 約 48 | ISO 週 2026w23 · 6/1〜6/5 は開催なし |
| 封印窓合計 | **約 384** | 500 未満 · プリセット層最終判定として許容 |

```yaml
periods:
  design_material: "2025-01-01--2026-02-28"
  validation: "2026-03-01--2026-04-30"
  sealed_test: "2026-05-01--2026-06-07"
  db_actual_data_end: "2026-06-07"
  v2c_oof_artifact_end_before_extension: "2026-02-28"
  oof_extension_target: "2026-06-07"
  sealed_race_count_expected: 384
  sealed_race_count_may: 336
  sealed_race_count_june_partial: 48
```

**方針**: 6 月末 OOF 到着を待たず、DB 到着済みの **2026-06-07** で封印窓を切る。

**汚染ルール（指南書 §4.3 準拠）**

- 設計材料窓の結果確認後の再調整は探索扱い。
- 検証窓は 1 ラウンド比較 → 候補固定 → 封印開封。反復イタチは検証窓も汚染する。
- 封印開封後の再調整は探索。新封印期間が必要。

## 5. R0 封印との関係

| 項目 | 内容 |
| --- | --- |
| R0 正本 | [`phase_r_r0_new_holdout_seal_20260605.md`](./phase_r_r0_new_holdout_seal_20260605.md) |
| R0 封印 | `sealed_2026Q2` 2026-04-01〜2026-06-30（L1 · R-G5 用） |
| U4 宣言 | **プリセット再設計レーン専用** に 4 月を検証窓へ割当。L1 昇格判断は R0 を維持 |
| 記録 | R0 evidence に U4 による 4 月の検証窓移管を追記する（別タスク） |

## 6. 設計根拠（要約）

### 6.1 中穴 — 10〜20 倍帯（クロスプリセット）

分散 6 点の 743% は根拠に使わない。以下を根拠とする。

| 旧プリセット | 10〜20 倍帯回収率 | 買い目数 |
| --- | ---: | ---: |
| 標準 | 178.2% | 132 |
| 積極 | 231.9% | 220 |
| 勝負 | 240.2% | 205 |

### 6.2 標準 — 微調整前の解剖対象

| 論点 | 監査値・メモ |
| --- | --- |
| 2025-10 単月 | 回収 0% · -60,300 円 |
| 2026-01〜02 | ROI -85.9% · 97 買い目 · 的中 2 |
| ワイド | 27 点 · 回収 0% · -30,600 円 |
| 主力 | 単勝・馬単は全体では強い |

**ステップ 1 結論（[失敗解剖](./phase_t_u4_standard_failure_dissection_20260610.md) · [追加分解](./phase_t_u4_standard_failure_followup_20260610.md)）**

| 項目 | 旧 | U4 修正後 |
| --- | --- | --- |
| ワイド | 見直し候補 | **標準から除外 AB**（検証窓） |
| 馬単 | 抑制候補 | **静的抑制は見送り**（悪化月損失は買い目数由来の可能性） |
| 10〜20 倍帯 | ゲート候補 | **ゲート化は見送り**（通期・クロスプリセットで利益源泉） |
| EV 1.25 以上 | 見直し候補 | **閾値変更は見送り**（EV 健全性監視へ） |
| 新規 | — | **(a) 期待的中 vs 実的中 · (b) 開催条件 · サーキットブレーカー** |

- 診断完了。標準は通期強・悪化月は全面崩壊。モデル優位が消える月を事前検知する仕組みがない。
- **(a) 結果**: 2025-10 は z=-1.47・実的中0（期待2.07）。1〜2月は z>-2 だが回収14%。z 単独では較正アラート未満 → **ROI 併用のサーキットブレーカー**を設計する。
- **(b) 結果**: 悪化月は冬シーズン・芝100%。京都38%・東京24%・小倉17%に買い目集中。開催条件ゲートは候補。

**標準の改善優先順位**: ①ワイド除外 AB → ②(a)(b)完了 → ③ローリング型サーキットブレーカー → ④必要なら馬単・EV・帯の局所調整。

### 6.3 集中 — 勝負継承

| 論点 | 内容 |
| --- | --- |
| 全体 | ROI 133.1% · 純利益 441,150 円 |
| 見送り率 | 59.7%（ゲートは機能） |
| S04 0% | EV 通過後未採用 12 点が全外れ。全買いではない |
| 抑制方針 | 購入率低下を目的化しない。EV 下位帯から段階カット · 10〜20 倍帯は温存 |

### 6.4 守備 — ゼロベース

| 論点 | 監査値 |
| --- | ---: |
| 購入レース | 13 |
| 購入率 | 0.32% |
| ROI | 76.2% |

U1 微調整では直らない。参戦率目標 3〜8%。合格条件に回収 100% 超・月次参戦ありを含める。

## 7. 作業順序

| 優先 | 作業 | 出力 |
| ---: | --- | --- |
| 0 | v2c 較正 OOF 延伸（〜2026-06-07）+ 決済サプリ同期 | **完了** — [延伸 evidence](./phase_t_u4_v2c_oof_extension_20260610.md) · 948 レース · fold 14–15 |
| 0b | 監査の `data_gap` 注記（OOF 欠損であり DB 欠損ではない） | review メタデータ |
| 1 | 標準失敗解剖（2025Q4 · 2026-01〜02） | **完了** — [失敗解剖](./phase_t_u4_standard_failure_dissection_20260610.md) · Q4 93% · 1〜2月 14% |
| 1a | 標準追加分解 (a) 期待的中 vs 実際 (b) 開催条件 | **完了** — [追加分解](./phase_t_u4_standard_failure_followup_20260610.md) |
| 2 | 中穴 v0 構築バグ診断 | **完了（invalid）** — [診断](./phase_t_u4_mid_range_design_20260610.md) |
| 2a | 中穴候補プール再構築 | **着手** — [起票](./phase_t_u4_mid_range_pool_rebuild_entry_20260610.md) |
| 2b | 中穴プール分析やり直し | **研究保留・本線外** — [プール分析](./phase_t_u4_mid_range_pool_analysis_redo_20260610.md) |
| 3 | **集中 focus 設計 v3.1** | **クローズ** — [focus v3.1](./phase_t_u4_focus_design_v31_20260610.md) · `focus=gamble_v1` |
| 3a | ステーク会計統一 | FPA001 / focus v31 / 本番 MILP の3系統比較 · **守備設計前必須** |
| 3b | UI/API `gamble`→`focus` 改名 | legacy alias 維持 |
| 4 | 標準ワイド除外 AB（フォワード） | 2026-06-08 以降で確認 |
| 5 | 守備ゼロベース設計 | 真プール · ステーク会計確定後 |
| 6 | サーキットブレーカー設計 | 的中率は勝負12.4%継承 · DD閾値は会計統一後 |
| 7 | 設計材料窓 BT + 検証窓比較 | U4 ablation evidence |
| 8 | 封印窓開封・最終判定 | adoption / continue_review |

## 8. U3 クローズ

| 項目 | 値 |
| --- | --- |
| U3 status | **`superseded_by_u4`** |
| U3 正本 | [`phase_t_u3_remaining_preset_redesign_entry_20260610.md`](./phase_t_u3_remaining_preset_redesign_entry_20260610.md) |
| 理由 | 五プリセット監査と合議により、棚上げではなく再設計起票へ移行 |

## 9. 参照

| 種別 | パス |
| --- | --- |
| 性能監査 | [`docs/review/20260610_five_presets_performance_audit_fpa001/`](../../review/20260610_five_presets_performance_audit_fpa001/) |
| U0 正本 | `artifacts/monitoring/phase_t_u0_three_model_full_comparison_202501_202602.json` |
| 標準 reopt | `artifacts/portfolio_opt/phase_t_u_v2c_standard_reopt_20260610/` |
| 指南書 | [`backtest_reporting_guide.md`](../../guide/backtest_reporting_guide.md) §4 |

JSON 正本: `artifacts/monitoring/phase_t_u4_preset_lineup_redesign_entry_20260610.json`
