# PLAY モード（遊びモード）廃止 — 2026-06-04

Status: **確定**（実装 commit `393209c`）

## 背景

P17 で導入した PRO/PLAY 2 vessel は、統計分離と心理規律のため Doctrine Vol.VI に沿って実装された。運用開始後、以下の理由から **PLAY モード自体を製品から削除**し、本格運用（PRO）に一本化する判断を行った。

- UI/導線の複雑さ（vessel 分岐・PLAY 専用 API・残額管理）が日常運用の認知負荷を上げていた
- 勝負（`gamble`）相当の体験は PRO の `pro_race_tactic=gamble` で代替可能
- 採用ゲート保護は `pro_mode_stats_filter` による歴史 PLAY 行除外で継続可能

## 決定事項

| #   | 決定                                                                                         |
| --- | -------------------------------------------------------------------------------------------- |
| 1   | **PLAY API 一式を削除**（`/api/play/sessions/*`）                                            |
| 2   | **`PredictRaceRequest` から `session_mode` / `play_session_id` / `play_race_stance` を削除** |
| 3   | **フロント `/play/*` を削除**。`/play`・`/play/:path*` は `/pro` へ 301                      |
| 4   | **PLAY 専用コンポーネントを削除**（`PlayModeStartDialog`、`V2PlayBalanceBar` 等）            |
| 5   | **本番 UI は `/pro` のみ**（Dev `/dev/pro` は従来どおり）                                    |

## 不変（後方互換・運用）

- 旧 PLAY スナップショット JSON の `session_mode=play` フィールドは読込時に無視可能（レスポンス legacy フィールドは残置）
- `var/play_mode/` 配下のデータは admin / local purge で削除可能（正本ストレージではなくなる）
- 週次集計・auto-halt は `pro_mode_stats_filter` で PLAY 行を引き続き除外

## 仕様正本の更新

- [`webui-guide.md`](../../spec/webui-guide.md) §1.1.6・§9.1–§9.2
- [`api-and-data-contract.md`](../../spec/api-and-data-contract.md) §4.5・§4.13 廃止
- [`system-design.md`](../../spec/system-design.md) §7.3

## Doctrine との関係

Vol.VI §06 の「器分離」思想は **PRO 単一 vessel + 戦術プリセット（`gamble` 含む）** に集約する。Doctrine 素材（`work/materials/vanguard_doctrine_vol6_treasury.html`）の PLAY 記述は **設計史**として残し、製品仕様正本からは外す。
