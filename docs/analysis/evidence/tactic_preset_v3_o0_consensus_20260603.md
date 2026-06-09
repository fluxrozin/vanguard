# Phase O0: 戦術プリセット v3 設計合議

- generated_at: `2026-06-03`（設計凍結 · 実装未着手）
- plan: [`docs/history/plans/tactic-preset/tactic-preset-v3-design-plan.md`](../../history/plans/tactic-preset/tactic-preset-v3-design-plan.md)
- design: [`docs/history/plans/tactic-preset/tactic-preset-v3-design.md`](../../history/plans/tactic-preset/tactic-preset-v3-design.md)
- doctrine: [`docs/doctrine/vanguard_doctrine_vol3_means.html`](../../doctrine/vanguard_doctrine_vol3_means.html) §07
- o0_verdict: `design_frozen_pending_o1`
- implementation: `not_started`

## 1. 合議サマリ

| 項目                                    | 判定                                      |
| --------------------------------------- | ----------------------------------------- |
| 四プリセット定義（保守/分散/積極/勝負） | **PASS** — Doctrine §07 と design §2 一致 |
| v2 `aggressive` → v3 `gamble`           | **PASS** — プロファイル実体の改称         |
| v3 新 `aggressive`（参戦機会最大化）    | **PASS** — v2 数値流用禁止                |
| Standard + TacticDelta                  | **PASS** — O1 実装契約                    |
| selector 同梱（O1）                     | **PASS** — preset 単独実装禁止            |
| v31 Phase N / E5                        | **PASS** — スコープ外確認                 |
| O0 クローズ                             | **設計凍結** — O1 着手可（本番反映は O2） |

## 2. チェックリスト（§4 正本）

| #   | 確認項目                            | 判定     | 合議メモ                                                          |
| --- | ----------------------------------- | -------- | ----------------------------------------------------------------- |
| 1   | 四プリセット目的関数 = doctrine §07 | **PASS** | 保守=DD最小 · 分散=的中頻度 · **積極=参戦機会** · **勝負=期待値** |
| 2   | v2 aggressive → gamble 後方互換     | **PASS** | §3 方針確定（snapshot / API / PLAY）                              |
| 3   | 新 aggressive ≠ v2 aggressive       | **PASS** | `max_participation` · greedy · 単勝/馬連/ワイド                   |
| 4   | 不変 4 要素                         | **PASS** | Delta 禁止フィールド固定                                          |
| 5   | 標準 = Delta なし                   | **PASS** | `pro_race_tactic=null`                                            |
| 6   | O1 selector 同梱                    | **PASS** | `single_race_opt` + `select_tactic_race_tickets`                  |
| 7   | PLAY × 勝負非表示                   | **PASS** | Vol.VI §06 · PRO のみ `gamble` 選択可                             |
| 8   | Phase N 禁止事項                    | **PASS** | D6 gate / E5 再開なし                                             |

## 3. 後方互換（O0 確定 · O1 実装）

| 入力                                       | O0 合議                                                                                            |
| ------------------------------------------ | -------------------------------------------------------------------------------------------------- |
| 保存 snapshot `pro_race_tactic=aggressive` | **v2 意味 = 勝負** として表示。タイムラインラベル「勝負（旧:積極）」可。**再予測は v3 キーに従う** |
| API / UI `aggressive` 送信（v3 以降）      | **新積極**。breaking change — **UI と API を同一リリース** · OpenAPI に注記                        |
| API / UI `gamble`                          | **PRO 第 4 戦術（勝負）** として新規公開。PLAY `all_in` 内部キーと名前空間分離を維持               |
| legacy `gamble`（PLAY all-in）             | **変更なし** — doctrine 外                                                                         |

## 4. C#21（切替タイミング）

**O0 合議: 中間案 (C) を v3 でも維持**

- 実装: レース毎の `pro_race_tactic` 変更を**許可**（現行どおり）
- UX: セッション開始時・週次区切りでの戦術固定を**推奨**（強制しない）
- 監視: 切替頻度は §5.13 / 層 C で**監視のみ**（自動配分変更なし）
- doctrine-integration-plan §10 C#21 の (C) と矛盾なし

## 5. R#19 差分（doctrine-integration-plan 同期待ち）

| 項目         | plan v2.8 記載                    | v3 O0 正本                               | O1 同期                             |
| ------------ | --------------------------------- | ---------------------------------------- | ----------------------------------- |
| 束の数       | 保守/標準/分散/**積極**（4+標準） | 保守/分散/**積極/勝負** + 標準           | `doctrine-integration-plan` R#19 行 |
| 積極の券種   | 単勝・馬単（v2.7）                | **単勝・馬連・ワイド**                   | §5.17.6.5 整合表                    |
| 期待値最大化 | 「積極」に帰属                    | **`gamble`（勝負）**                     | 同上                                |
| PLAY 制約    | PLAY × 積極禁止                   | **PLAY × 勝負非表示**（PRO gamble のみ） | `webui-guide` §9.4                  |

| **O0**: 差分は本 evidence + design に固定。**plan.md 本文改訂は O1-e docs-sync で実施済**（2026-06-03）。

## 6. O1 着手ゲート

- [x] O0 合議 evidence レビュー
- [x] O1 計画レビュー — [`tactic_preset_v3_o1_plan_review_20260603.md`](./tactic_preset_v3_o1_plan_review_20260603.md) **PASS**
- [ ] O1-PR1 実装（Delta 基盤）
- [ ] OpenAPI export + frontend types（O1-d）
- [ ] OOF（O2）— 本番 flag は O2 GO 後

## 7. 禁止（継続）

- v31 E5 / D6 ゲート再探索
- 不変 4 要素の Delta 化
- O0 段階の本番 TOML / portfolio 変更
