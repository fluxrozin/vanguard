# データ到達待ちバッチ（優先 1–6）— 2026-05-30

## 概要

新週 DB 未到達（w22/w23 **0 行**）の状態で、[`execution-backlog.md`](../../guide/execution-backlog.md) 優先 1–6 を小項目含め一括実行した。

**追記（2026-06-01）**: OTP 運用締め後に `probe-doctrine-forward-weeks` を再実行。**結果は変わらず**（`p0_ready=false`・`w1_ready=false`）。正本 JSON は `artifacts/monitoring/doctrine_layer_a/forward_week_probe_latest.json`（リポジトリ更新済）。詳細: [`doctrine_integration_p0_w22_data_wait_20260526.md`](doctrine_integration_p0_w22_data_wait_20260526.md) §再プローブ（2026-06-01）· [`otp_ops_recommended_sequence_20260601.md`](otp_ops_recommended_sequence_20260601.md)。

---

## 1. 日次プローブ

| コマンド                                            | 結果 | 出力                                                   |
| --------------------------------------------------- | ---- | ------------------------------------------------------ |
| `uv run task analysis:probe-doctrine-forward-weeks` | ✅   | `p0_ready=false`, `w1_ready=false`, `db_ready_count=0` |
| `uv run task analysis:probe-p6-skip-races`          | ✅   | `any_skip=false`                                       |

**解釈**: w22（P0）・w23（Doctrine W1）は未到達。到達後トリガは変更なし（`probe-doctrine-forward-weeks` → 本実行）。

---

## 2. PLAY owner 確認

| 項目                                     | 結果                                          |
| ---------------------------------------- | --------------------------------------------- |
| `test_play_session_owner.py`（3 件）     | ✅ PASS — 所有者一致 / 他人拒否 / legacy 拒否 |
| `test_play_sessions_api.py`（10 件）     | ✅ PASS — API 層で他人セッション 404          |
| `test_play_session_isolation.py`（4 件） | ✅ PASS — PRO/PLAY 分離                       |

**判定**: マルチユーザー計画 Phase 2「PLAY owner チェック」を **自動回帰で充足**（2026-05-30）。ブラウザ手動は OAuth セッション 2 ユーザーでの任意追確認とする。

---

## 3. 戦術 v2 staging 観察

| 項目                                       | 結果                                                                                  |
| ------------------------------------------ | ------------------------------------------------------------------------------------- |
| `VANGUARD_TACTIC_PROFILE_V2` 既定          | **ON**（`config.py` `default=True`）                                                  |
| Gate 2 判定                                | **条件付き GO（staging）** — [OOF 20260530](./tactic_preset_redesign_oof_20260530.md) |
| `uv run task quality:backend`              | ✅ lint / format / type / **1133 tests** PASS                                         |
| 戦術 v2 単体（profile / selector / stake） | ✅ **30 passed**                                                                      |
| §6.1 相対順位                              | **3/6 未達** — monitoring 継続（再チューニングは合議判断）                            |
| O5 フラグ削除                              | **観察開始 2026-05-30** — 無障害 **2 週間**後が最早（plan §8 O5）                     |

---

## 4. P17 Stage 5 監視

**実行**: `docker compose up -d api frontend app-db` → `bash scripts/monitor_p17_stage5.sh`

| 区分                                        | 結果        | 備考                                                |
| ------------------------------------------- | ----------- | --------------------------------------------------- |
| Legacy API（無認証 curl）                   | **401**     | マルチユーザー OAuth 後は認証壁が先（410 到達前）   |
| Legacy API（単体 TestClient + auth bypass） | **410** ×3  | `test_fetch_single_race_option_presets_endpoint` 等 |
| `/pro`, `/play`                             | **307**     | 未ログインリダイレクト（想定内）                    |
| `/legacy`                                   | **200**     | 参照 UI                                             |
| PLAY isolation pytest                       | ✅ 4 passed | monitor スクリプト内                                |
| forward probe（monitor 内）                 | ✅          | §1 と同値                                           |

**判定**: Stage 5 **4a（410 挙動）** は単体テストで PASS。**4b（観察週アクセスログゼロ）** は w23 到達後。

---

## 5. 層 B+ replay（B+-4 更新）

**variant**: `prod_post_p3_go_20260530` · **`--no-sync-run-meta`**

| 週  | n_bets | ROI（券種合算） | auto_halt |
| --- | ------ | --------------- | --------- |
| w10 | 52     | 0.541           | halt      |
| w11 | 73     | 1.191           | halt      |
| w12 | 81     | 0.459           | halt      |
| w13 | 71     | 0.881           | halt      |

**規律**: `progress.json` 非更新 ✅ · Gate §A 代用禁止 ✅ · 2026-05-28 B+-4 数値と **一致**（再現確認）。

**付帯**: `bash scripts/run_doctrine_layer_a_weekly.sh 2026w23 --dry-run` ✅（preflight `ready=true`、本実行は DB 待ち）。

---

## 6. 合議・正本同期

| 項目                          | 状態                                                                                                                                                                                                                                                                          |
| ----------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Gate 1–4 正式下書き           | **2026-05-28 起票済** — [G1](./doctrine_integration_gate1_formal_draft_20260528.md) / [G2](./doctrine_integration_gate2_formal_draft_20260528.md) / [G3](./doctrine_integration_gate3_formal_draft_20260528.md) / [G4](./doctrine_integration_gate4_formal_draft_20260528.md) |
| §10 次クォーター持ち越し      | #19 最大連敗 UI · #20 裁量枠 · O2 Vol.III HTML — **変更なし**                                                                                                                                                                                                                 |
| O4 legacy 410 時期            | P17 Stage 5 後 · 本番ログ w23 待ち                                                                                                                                                                                                                                            |
| checklist / execution-backlog | **本バッチで同期**（2026-05-30）                                                                                                                                                                                                                                              |

---

## 到達後の即時トリガ（変更なし）

```bash
uv run task analysis:probe-doctrine-forward-weeks
# p0_ready → scripts/ops/p0a_w21_full_chain.sh（w22）
# w1_ready → bash scripts/run_doctrine_layer_a_weekly.sh 2026w23
```

## 関連

- [P0 data wait](./doctrine_integration_p0_w22_data_wait_20260526.md)
- [pre_data_wait batch 20260528c](./doctrine_integration_pre_data_wait_ops_batch_20260528c.md)
- [tactic v2 OOF](./tactic_preset_redesign_oof_20260530.md)
- [multi-user Phase 5](./multi_user_auto_predict_phase5_cutover_20260529.md)
