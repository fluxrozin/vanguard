# F3 / A4 — 買い目作り直し付き本番経路 設計 — 2026-07-30

## 要点

- **目的**: 予測補正を本番に載せるとき、買い目も同じ予測から作り直す手順を固定する。
- **結論**: 追加の別スイッチは不要。校正レイヤを `eval_lomo_platt` にすると、既存の推論が買い目まで追従する。
- **禁止**: 合議前の切替 · 本番 TOML の自動差替 · 閾値だけの緩和。

根拠: [`f3_a4_ev_lane_shadow_20260730.md`](./f3_a4_ev_lane_shadow_20260730.md)

---

## 1. なぜ必要か

| モード                             | 予測              | 買い目              | 結果の見え方               |
| ---------------------------------- | ----------------- | ------------------- | -------------------------- |
| `shadow_dual`（現行観測）          | 本番=WF · 影=eval | 本番は WF のまま    | 影の予測差だけ見える       |
| 影ゲートを空の買い目で測る（A4-2） | eval              | **空**              | 期待値不足に見える（誤り） |
| `eval_lomo_platt`（本番候補）      | eval              | **eval から再計算** | A4-3 と同型（BET 約 26%）  |

「予測だけ差し替え・買い目は旧のまま」は、見送り判定を壊す。採用案に含めない。

---

## 2. 本番経路（コード上の事実）

1. `VANGUARD_STAGE1_CALIBRATION_LAYER=eval_lomo_platt`
2. 推論エンジンの **active** 勝率が eval_lomo になる
3. `predict_race` → `_build_realtime_candidates` → `_build_ticket_candidates` が **その勝率**で買い目を作る
4. NO_BET ゲートも同じ候補で評価される

共有ヘルパ（shadow / 検証用）: `src/vanguard/analysis/live_ticket_from_probs.py`

---

## 3. Q-CAL-LIVE-2 可決時の手順（手動）

| 順  | 作業                                                          | 確認                                                             |
| --- | ------------------------------------------------------------- | ---------------------------------------------------------------- |
| 1   | eval_lomo 成果物が `artifacts/models/` にある                 | `stage1_calibrator_eval_lomo_platt.joblib`                       |
| 2   | `.env` を `VANGUARD_STAGE1_CALIBRATION_LAYER=eval_lomo_platt` | 合議可決後のみ                                                   |
| 3   | 投入前検証                                                    | `uv run task app:verify-cal-live-1-shadow-dual` 相当の成果物確認 |
| 4   | API 再起動                                                    | `docker compose restart api`                                     |
| 5   | ログ                                                          | `calibration_layer=eval_lomo_platt`                              |
| 6   | 1 開催で BET 率 · 見送り理由を記録                            | 週次 JSON · gap 監視                                             |

**ロールバック**: env を `wf_default`（または削除）→ API 再起動。TOML は触らない。

---

## 4. Done 条件（可決後 1 週）

1. 本番出力の校正ラベルが eval_lomo である
2. 見送り理由に「空買い目由来の偽 EV」パターンが無い（候補チケット数が 0 なのに `min_race_ev` だけ、が常態化しない）
3. 週次の買える割合が、shadow の買い目再計算結果と大枠で矛盾しない
4. 問題時は当日中に wf_default へ戻せる

---

## 5. 合議前にやった実装（本番既定は不変）

| 項目          | 内容                           |
| ------------- | ------------------------------ |
| EV レーン検証 | A4-3 · BET 26.4%               |
| WP-5 修正     | 影ゲート評価時も買い目を再計算 |
| 共有ヘルパ    | `live_ticket_from_probs.py`    |

---

## 6. 更新履歴

| 日付       | 内容                         |
| ---------- | ---------------------------- |
| 2026-07-30 | 初版 — Q-CAL-LIVE-2 再表決用 |
