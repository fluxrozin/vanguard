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
| 3   | **フロント `/play/*` を削除**。`/play`・`/play/:path*` は `/` へ 301                         |
| 4   | **PLAY 専用コンポーネントを削除**（`PlayModeStartDialog`、`V2PlayBalanceBar` 等）            |
| 5   | **本番 UI は `/` のみ**（Dev `/dev` は従来どおり）                                           |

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

## 残務完走（2026-06-04）

| #   | 項目                                                                                             | 状態                       |
| --- | ------------------------------------------------------------------------------------------------ | -------------------------- |
| 1   | `scripts/monitor_p17_stage5.sh` — `/play` 301/308 期待 · `test_weekly_scripts -k play_mode` 正本 | ✅                         |
| 2   | `var/play_mode/` ローカル purge（存在時）                                                        | ✅ N/A（ディレクトリなし） |
| 3   | 計画書 PLAY スコープ整理（逆順馬単 Phase R 等）                                                  | ✅                         |
| 4   | `build_single_race_option_presets` docstring の PLAY 言及除去                                    | ✅                         |

**統計分離テスト正本**（PLAY 廃止後）:

```bash
uv run pytest tests/unit/test_weekly_scripts.py -k play_mode -v
uv run pytest tests/unit/analysis/test_auto_halt.py -k excludes_play_mode -v
```

旧 `tests/unit/services/test_play_session_isolation.py` は PLAY API 削除に伴い **廃止**（機能は上記に移管）。

## Follow-up: URL `/pro` プレフィックス廃止（2026-06-04）

PLAY 廃止後も残っていた **`/pro/*`** を撤去し、本番 **`/` 根**・Dev **`/dev` 根** に統一した。旧 URL は 301 互換。

- 証跡: [`pro_url_prefix_removal_20260604.md`](pro_url_prefix_removal_20260604.md)
- 仕様: [`webui-guide.md`](../../spec/webui-guide.md) §9.1 · [`results-history.md`](../../history/results-history.md) §6.32
