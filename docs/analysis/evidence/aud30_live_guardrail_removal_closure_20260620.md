# AUD-30 — ライブ週次ガードレール削除 — クローズ — 2026-06-20

- generated_at: `2026-06-20`
- 合議: [`aud30_live_guardrail_removal_council_minutes_20260620.md`](./aud30_live_guardrail_removal_council_minutes_20260620.md)
- 実装計画: [`aud30_live_guardrail_removal_plan_20260620.md`](../plans/aud30_live_guardrail_removal_plan_20260620.md)

## 要点

- **目的**: 本番ライブへの週次ガードレール適用をコードから削除し、監視のみの姿勢を固定する。
- **結論**: **Phase 1 完了** — live 経路削除 · spec/ops 同期 · `quality:backend` PASS。
- **本番 TOML 変更**: **なし**

---

## 1. Done 条件

| #   | 条件                                                      | 状態    |
| --- | --------------------------------------------------------- | ------- |
| 1   | live 経路で `apply_live_portfolio_guardrail` が呼ばれない | ✅      |
| 2   | `VANGUARD_LIVE_GUARDRAIL_ENABLED` 完全削除                | ✅      |
| 3   | 週次 JSON に `guardrail_multiplier` が引き続き記録される  | ✅ 維持 |
| 4   | `test_guardrail_multiplier.py` · preview 系テスト PASS    | ✅      |
| 5   | spec §4.14 I3 と ops §4.2.3a/4.2.4 が整合                 | ✅      |

---

## 2. コード変更

| ファイル                      | 変更内容                                                                                                                                                                               |
| ----------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `guardrail_multiplier.py`     | `apply_live_portfolio_guardrail` / `is_live_weekly_guardrail_enabled` 削除 · `apply_runtime_bet_size_override` 追加 · 監視スナップショット `live_weekly_guardrail_enabled: False` 固定 |
| `prediction_service.py`       | `_load_portfolio_params()` で `apply_runtime_bet_size_override` のみ呼び出し                                                                                                           |
| `config.py`                   | `live_guardrail_enabled` 削除                                                                                                                                                          |
| `dev_investigation_report.py` | 監視スナップショット表示に簡略化                                                                                                                                                       |

---

## 3. 品質ゲート

```bash
uv run task quality:backend
```

- **結果**: PASS（2435 passed · 14 skipped）

---

## 4. spec / ops 同期

| 文書                       | 節       | 内容                                     |
| -------------------------- | -------- | ---------------------------------------- |
| `operations-guide.md`      | §4.2.3a  | AUD-30 削除完了 · 監視のみ               |
| `operations-guide.md`      | §4.2.4   | ライブ週次ガードレール行を削除済みに更新 |
| `api-and-data-contract.md` | §4.14 I3 | 本番ライブは週次乗数非適用を明記         |

---

## 5. Phase 2（対象外 · 別合議）

| 項目                                     | 備考     |
| ---------------------------------------- | -------- |
| 購入停止向け UX 読み替え                 | Frontend |
| 週次 `run_weekly_pipeline` rollback 記録 | 別途合議 |

---

## 6. 更新履歴

| 日付       | 内容                           |
| ---------- | ------------------------------ |
| 2026-06-20 | Phase 1 クローズ — v42 X1 完了 |
