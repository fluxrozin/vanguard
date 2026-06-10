# Phase T U4 — 中穴候補プール再構築起票

## 要点

- **目的**: プリセット前の真の 10〜20倍 OOF 候補プールを構築し、v0 再設計の前提を直す。
- **blocker 解消**: `candidate_pool_rebuild_required`
- **前提**: [v0 構築バグ診断](./phase_t_u4_mid_range_design_20260610.md) で旧プールは invalid と確定。

## 必須仕様

| 項目 | 要件 |
| --- | --- |
| 候補生成 | プリセット選定**後**ではなく**前** |
| `ticket_key` | `race_id` + `bet_type` + 組番 |
| オッズ帯 | 主 10〜20倍 · 分析用 9〜22倍可 |
| top-k | 分析プールでは過度に削らない（全出走馬ベース） |
| min/max odds | 既存プリセット portfolio 制約を**継承しない** |
| base_tactic | **diversify 禁止** · neutral 基底 |
| `selected_by_*` | 後付けタグ可 · **プール生成条件に使わない** |
| EV / confidence rank | **レース内**で算出 |

実装モジュール: `src/vanguard/analysis/phase_t_u4_mid_range_candidate_pool.py`

## サニティ基準（不合格ならプール無効）

| 項目 | 合格目安 |
| --- | --- |
| 10〜20倍候補ありレース率 | 全レースの 90% 超 |
| レースあたり候補数中央値 | 複数（目安 5 以上） |
| 総候補数 | 数千以上 |
| `ticket_key` | race_id なし重複で潰れない |
| EV パーセンタイル分布 | 0〜1 に広く分布 |
| v0-a / v0-b | 設計差が成績差に反映 |
| プリセット和集合 | **完全一致なら失敗** |

## 検証窓サニティゲート（再発防止）

設計窓で以下を満たすまで検証窓を解錠しない。

1. 候補プールサニティ合格
2. 購入率が目標 5〜15% の ±50% 以内
3. v0 候補同士が非同一
4. プリセット重複率が事前上限以下
5. `unique_profit_after_overlap_exclude` 評価可能
6. TOML に矛盾なし

## 実装順序

1. `collect_true_candidate_pool_rows` + `evaluate_candidate_pool_sanity`
2. 設計窓でプール生成・サニティ実行
3. プール分析（券種・帯・EV ランク）のやり直し
4. 設計窓のみ v0 再設計（neutral 基底）
5. 設計窓サニティ通過後 · 2026-06-08 以降フォワードで検証
6. TacticProfile 新設

## 初回実行結果（2026-06-10）

設計窓（2025-01〜2026-02）で真プールを生成し、サニティ**合格**。

| 指標 | 値 |
| --- | ---: |
| 総候補行 | 133,886 |
| 10〜20倍帯行 | 105,733 |
| 候補ありレース率 | 100%（4013 / 4013） |
| レースあたり中央値 | 33 |
| `ticket_key_with_race` 一意 | 133,886（潰れなし） |
| EV パーセンタイル（10〜20倍） | 0〜1 に分布（中央 0.5） |

**旧プールとの差**: 382行・340レース → 母集団定義の修正が効いている。

**実装で直した生成バグ**

- 単勝候補が上位5頭に限定されていた → 全出走馬を使用
- Kelly 最小購入額で中穴馬が候補から落ちていた → 分析用 fixed 100円
- オッズ帯判定が EV 由来 implied に依存 → 単勝は市場単勝オッズで判定

## コマンド

```bash
uv run task analysis:run-phase-t-u4-mid-range-pool-rebuild
```

JSON 正本: `artifacts/monitoring/phase_t_u4_mid_range_pool_rebuild_20260610.json`

## 次ステップ

1. ~~プール分析のやり直し~~ — [完了](./phase_t_u4_mid_range_pool_analysis_redo_20260610.md)（研究保留判定）
2. v0 再設計は **不要**（キル基準未達）
3. 設計窓サニティゲート通過後 · 2026-06-08 以降フォワード検証
4. TacticProfile 新設
