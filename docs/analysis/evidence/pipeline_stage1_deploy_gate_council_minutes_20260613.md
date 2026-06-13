# DL-C1 Gate 合議議事録 — 週次 Stage1 deploy 正本化

## 要点

- **日付**: 2026-06-13
- **判定**: **可決** — shadow なし · **即時 primary 切替**（ユーザー指示「shadow 不要」）
- **合議者**: 開発担当（チャット起票 · ユーザー指示「合議に進んで」→「shadow 不要」）

| 票番 | 決定                                                           | 状態    |
| ---- | -------------------------------------------------------------- | ------- |
| Q-G1 | 週次 sim の Stage1 正本 = **deploy 優先 + OOF フォールバック** | ✅ 可決 |
| Q-G2 | Meta R3 学習 = **`pred_proba`（OOF）維持**                     | ✅ 可決 |
| Q-G3 | 切替 = **即時 primary**（スパイク PASS 根拠 · shadow 省略）    | ✅ 可決 |
| Q-G4 | フラグ = **`VANGUARD_WEEKLY_USE_DEPLOY_PROBA`**（API と分離）  | ✅ 可決 |
| Q-G5 | **Q-C3 supersede** — 即時（Q-G1 · Q-G3 可決に伴う）            | ✅ 可決 |

---

## 1. 可決理由

1. PR-DLC-3 で deploy vs realtime の Stage1 L1 **0.016** を確認済みである。
2. 週次 BT が OOF のままでは **画面 Stage1 との乖離** が構造的に残る（ユーザー指摘どおり）。
3. Meta 学習と τ/t6 を変えずに **Stage1 層だけ** 寄せるのが DL-C1 の当初境界内である。
4. ユーザーが **shadow 1 週を不要** と指示したため、並走比較を省略し **即時切替** とする。

---

## 2. shadow 条件（ waived ）

当初案の shadow Done 条件（S-1〜S-4）は **適用しない**。ロールバックは `VANGUARD_WEEKLY_USE_DEPLOY_PROBA=0` で OOF に戻す。

---

## 3. Q-C3 supersede タイミング

| 状態                | Gate / `mvp_weekly` Stage1 正本               |
| ------------------- | --------------------------------------------- |
| PR-DLC-5 デプロイ後 | **deploy 優先**（Q-G1 有効 · Q-C3 supersede） |
| deploy 欠損 race    | **OOF フォールバック**（Q-C2 継続）           |

---

## 4. 次アクション

| 順  | タスク                                                                       | 担当 |
| --- | ---------------------------------------------------------------------------- | ---- |
| 1   | PR-DLC-5 実装（`filter_predictions_by_week` · live gate · フラグ既定 **1**） | 開発 |
| 2   | `operations-guide` §5.0 · `api-and-data-contract` §6.2 更新                  | 開発 |
| 3   | 次 P0 週から deploy 正本の週次 sim（R4 内再スコア + Step 6.5 監査）          | 運用 |

**本番 NAS `.env`**: **`VANGUARD_WEEKLY_USE_DEPLOY_PROBA=1`（既定）**。OOF に戻すときのみ `0`。

---

## 5. 参照

- パック: [`pipeline_stage1_deploy_gate_council_pack_20260613.md`](./pipeline_stage1_deploy_gate_council_pack_20260613.md)
- 親起票: [`pipeline_stage1_deploy_rescore_entry_20260613.md`](./pipeline_stage1_deploy_rescore_entry_20260613.md)
