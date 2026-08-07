# Q-CAL-LIVE-2b 可決 · eval_lomo 本番投入 — 2026-07-30

## 要点

- **決定**: 予測補正（eval_lomo）を本番 active にする。買い目は同じ予測から自動で作り直される。
- **手段**: `.env` の `VANGUARD_STAGE1_CALIBRATION_LAYER=eval_lomo_platt`（TOML は未変更）。
- **検証**: 投入前スモーク PASS · エンジン `calibration_layer=eval_lomo_platt`。

表決: [`stage1_live_calibration_q_cal_live_2_reopen_20260730.md`](./stage1_live_calibration_q_cal_live_2_reopen_20260730.md)  
設計: [`f3_a4_ticket_rebuild_prod_path_design_20260730.md`](./f3_a4_ticket_rebuild_prod_path_design_20260730.md)

---

## 1. 表決結果

| ID            | 内容                                      | 結果                                 |
| ------------- | ----------------------------------------- | ------------------------------------ |
| Q-CAL-LIVE-2b | eval_lomo 本番 active（買い目再計算付き） | ✅ **可決**（運用者指示 2026-07-30） |
| Q-CAL-LIVE-3  | 閾値のみ緩和                              | **否決維持**                         |

---

## 2. 実施手順ログ

| 順  | 作業                                                     | 結果                                          |
| --- | -------------------------------------------------------- | --------------------------------------------- |
| 1   | eval_lomo 成果物確認                                     | ✅ `stage1_calibrator_eval_lomo_platt.joblib` |
| 2   | `.env` 切替 `shadow_dual` → `eval_lomo_platt`            | ✅                                            |
| 3   | `uv run python scripts/verify_cal_live_1_shadow_dual.py` | ✅ PASS · engine `eval_lomo_platt`            |
| 4   | API 再起動                                               | 下記 §3                                       |
| 5   | 本番 TOML                                                | **未変更**                                    |

---

## 3. API / 本番ホスト

| 環境                  | 状態                                                                                    |
| --------------------- | --------------------------------------------------------------------------------------- |
| 開発ホスト `.env`     | ✅ `eval_lomo_platt` · 検証 PASS                                                        |
| ローカル docker `api` | 投入時点で未起動（再起動対象なし）                                                      |
| **NAS 本番 `.env`**   | **別作業が必要** — 本番ホストの `.env` も同じキーに変更し、`docker compose restart api` |

NAS 反映が終わるまで、公開 API（本番）は旧レイヤのままである。開発ホスト上の検証・ローカル起動分のみ新レイヤになる。

---

## 4. ロールバック

1. `.env` を `VANGUARD_STAGE1_CALIBRATION_LAYER=wf_default`（または `shadow_dual`）
2. API 再起動
3. TOML は触らない

---

## 5. 可決後 1 開催の観察（Done）

1. 校正ラベルが eval_lomo であること
2. 空買い目由来の偽 EV が見えないこと
3. 買える割合が A4-3（約 26%）と大枠で矛盾しないこと
4. 問題時は当日中にロールバックできること

---

## 6. 更新履歴

| 日付       | 内容                           |
| ---------- | ------------------------------ |
| 2026-07-30 | 可決 · `.env` 切替 · 検証 PASS |
