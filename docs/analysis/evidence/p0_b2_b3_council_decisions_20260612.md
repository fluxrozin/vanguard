# P0 合議 — B-2 p20 · B-3 BetTypeSpec（2026-06-12）

## 要点

- **目的**: P0 計画書の未確定 2 項目（B-2 p20 欠損 · B-3 BetTypeSpec 正本）を合議で固定する。
- **結論**: **p20 は fail-open**（昇格 gate も週次 forward と同じ）。**BetTypeSpec は 2026-06-02 Prod GO（案 C · env ON）を現行正本**とする。

## B-2 — 昇格文脈の `p20_weekly_bets` 欠損

| 項目   | 決定                                                                                          |
| ------ | --------------------------------------------------------------------------------------------- |
| 欠損時 | **fail-open** — `p20_value is None` のとき gate **通過**                                      |
| 根拠   | 週次 forward 監視（`doctrine_gate1_forward.adoption_gate_pass`）と意味論を揃える              |
| コード | **変更なし**（現行実装が fail-open）                                                          |
| テスト | §G-4 — `p20_weekly_bets` 欠損 summary で `verify_adoption_gate` / `adoption_gate_pass` が通過 |

## B-3 — BetTypeSpec 正本（5 問）

| #   | 質問                                            | 決定                                                                                                                                                                                                                                                                                                                     |
| --- | ----------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| 1   | Prod GO を「コード上の正」として維持するか      | **はい** — 2026-06-02 Prod GO（案 C · `SPEC=1` + `BUDGET_NEUTRAL=1`）                                                                                                                                                                                                                                                    |
| 2   | 層 B FAIL と Prod GO の関係                     | **Prod GO が現行正本**。v1 / v1.1 層 B FAIL は **履歴**（[v1 FAIL](./doctrine_integration_bet_type_spec_layer_b_20260602.md) · [v1.1 FAIL](./doctrine_integration_bet_type_spec_layer_b_v1_1_20260602.md)）。案 C 層 B **PASS** 後に [GO 可決](./doctrine_integration_bet_type_spec_prod_go_council_minutes_20260602.md) |
| 3   | `.env.example` / `.env.production.example` 既定 | **ON（1/1）** — GO 正本とテンプレを一致。`docker-compose` の `${…:-0}` は **env 未設定時の実行時フォールバック**（テンプレ未コピー時 OFF）                                                                                                                                                                               |
| 4   | 「実装未配線」と「実装済」                      | **実装済** に統一 — `bet_type_spec.py` + API / BT / MILP 配線済み                                                                                                                                                                                                                                                        |
| 5   | staging 検証必須期間                            | **必須期間は終了**（Prod GO 済み）。**新規 env 投入・ロールバック後の再 ON 時**は `app:verify-bet-type-spec-staging` を **推奨手順**として残す                                                                                                                                                                           |

## タイムライン（BetTypeSpec）

| 日付          | 事象                                                         |
| ------------- | ------------------------------------------------------------ |
| 2026-06-01    | C#25 案 A 可決 · spec 正本化                                 |
| 2026-06-02 AM | v1 / v1.1 層 B **FAIL**                                      |
| 2026-06-02 PM | 案 C 層 B **PASS** · Prod GO 合議 **可決** · NAS `.env` 反映 |
| 2026-06-12    | 本合議 — 四つ巴解消 · spec / env テンプレを GO 一本化        |

## 文書同期（PR-D1 スコープ）

- `docs/spec/system-design.md` §5.3（正本 · 変更最小）
- `docs/spec/optimization-design.md` §10.8
- `docs/spec/glossary.md` §5
- `docs/spec/webui-guide.md` §9.9.6.2
- `docs/spec/methodology-and-metrics.md`（p20 fail-open 1 行）
- `.env.example` / `.env.production.example`（コメント整合）

## 参照

- P0 計画: [`p0_fix_plan_20260612.md`](../plans/p0_fix_plan_20260612.md)
- Prod GO: [`doctrine_integration_bet_type_spec_prod_go_20260602.md`](./doctrine_integration_bet_type_spec_prod_go_20260602.md)
