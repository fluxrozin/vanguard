# 戦術プリセット v3 — staging 観察（ローカル dev + NAS）

> **後追い（2026-06-08）**: Operator 本番試用 GO — [`tactic_preset_v3_operator_prod_activation_20260608.md`](./tactic_preset_v3_operator_prod_activation_20260608.md) · AUD-26 **観察再開**（NAS 本番 · `/race/[id]`）。

- observed_at: `2026-06-04`
- gate: **O3 条件付き staging GO** — [`tactic_preset_v3_o3_council_minutes_20260603.md`](./tactic_preset_v3_o3_council_minutes_20260603.md)
- 手順正本: 同議事録 §6.1–§6.2 · [`tactic-preset-v3-design-plan.md`](../../history/plans/tactic-preset/tactic-preset-v3-design-plan.md)

## 1. 目的

O3 合議後の **staging 両系統**（ローカル dev · NAS）における初回 smoke である。本番 flag ON · TP-O5 · prod TOML 差替えは実施していない。

## 2. 環境

| 項目                         | 値                                                                                                                       |
| ---------------------------- | ------------------------------------------------------------------------------------------------------------------------ |
| ホスト                       | WSL2 · リポジトリ HEAD（作業ツリー）                                                                                     |
| `VANGUARD_TACTIC_PROFILE_V2` | **未設定**（`config.py` 既定 **ON**）                                                                                    |
| API（compose）               | `127.0.0.1:8000` · **再ビルド後 Recreate**（2026-06-04）                                                                 |
| Frontend（compose）          | `127.0.0.1:3000` · **再ビルド後 Recreate**（2026-06-04）                                                                 |
| ビルド                       | 初回: `DOCKER_BUILDKIT=0`（buildx symlink 欠如時）· **修復後**: `docker compose build` / `up -d --build`（buildx v0.34） |

## 3. 品質ゲート

| コマンド                                               | 結果                                                 |
| ------------------------------------------------------ | ---------------------------------------------------- |
| `uv run task quality:backend`                          | ✅ lint · format · type · **1514 passed**, 1 skipped |
| `uv run task quality:frontend`                         | ✅ lint · format · typecheck                         |
| `uv run pytest -k "tactic or gamble or aggressive" -q` | ✅ **48 passed**                                     |
| `uv run task app:smoke-tactic-preset-v3-staging`       | ✅ **pass**（再実行用）                              |

## 4. バックエンド — 四戦術 Delta 解決（ホスト `uv run`）

`PortfolioParams(max_bet_per_race=5000)` 基準 · `is_tactic_profile_v2_enabled()=true`。

| 戦術               | selector        | objective             | max_tickets | version |
| ------------------ | --------------- | --------------------- | ----------: | ------- |
| conservative       | greedy_marginal | min_drawdown          |           6 | v3      |
| diversify          | greedy_marginal | max_hit_frequency     |          25 | v3      |
| aggressive（積極） | greedy_marginal | **max_participation** |          20 | v3      |
| gamble（勝負）     | **milp**        | max_expected_profit   |          15 | v3      |

**legacy 写像**

| 入力         | version | 実行キー       |
| ------------ | ------- | -------------- |
| `aggressive` | v2      | **gamble**     |
| `aggressive` | v3      | **aggressive** |

## 5. フロントエンド — ラベル・5 択（ホスト Node）

`getProRaceTacticUiChoices({ sessionMode: "pro" })`:

**標準 · 保守 · 分散 · 積極 · 勝負**（5 表示）

| ケース                                              | 表示ラベル          |
| --------------------------------------------------- | ------------------- |
| snapshot `aggressive` + `tactic_profile_version=v2` | **勝負（旧:積極）** |
| `aggressive` + `v3`                                 | **積極**            |

## 6. HTTP / P17 補助 smoke

| 対象                     |                                                              HTTP | 備考                                                                                                                              |
| ------------------------ | ----------------------------------------------------------------: | --------------------------------------------------------------------------------------------------------------------------------- |
| FE `/pro`                |                                                               307 | 認証リダイレクト（想定内）                                                                                                        |
| FE `/play`               |                                                               301 | **PLAY 廃止** — `/pro` へ永久リダイレクト（想定内）                                                                               |
| FE `/legacy`             |                                                               200 | 隔離 UI 到達可                                                                                                                    |
| API legacy GET（無認証） |                                                               401 | OAuth 壁 · TestClient+bypass では 410（[`immediate_tasks_batch_1_to_7_20260602.md`](./immediate_tasks_batch_1_to_7_20260602.md)） |
| `monitor_p17_stage5.sh`  | 歴史 PLAY 行除外 pytest **PASS** · forward probe `w1_ready=false` | exit 2（DB 待ち · 戦術 staging とは独立）                                                                                         |

## 7. 判定（初回）

| ID  | 項目                                                     | 判定                                                                                                     |
| --- | -------------------------------------------------------- | -------------------------------------------------------------------------------------------------------- |
| S1  | 品質ゲート（backend + frontend）                         | **PASS**                                                                                                 |
| S2  | 四戦術 Delta · objective 分離（積極≠勝負）               | **PASS**（ホスト）                                                                                       |
| S3  | legacy v2 `aggressive` → 勝負表示                        | **PASS**（フロント定数）                                                                                 |
| S4  | `/pro` 手動 UI smoke（OAuth 後 · 各戦術で予測 1 レース） | **PASS**（オペレータ確認 · 異常なし）                                                                    |
| S5  | compose イメージ = 最新 HEAD                             | **PASS** — 再ビルド後コンテナ内 `resolve_pro_race_tactic_for_execution` 動作 · v2→gamble / v3→aggressive |
| S6  | NAS staging（同期 · compose · `/pro` smoke）             | **PASS**（オペレータ確認 · 異常なし）                                                                    |

**staging smoke 総合（2026-06-04）**: **PASS** — ローカル dev + NAS 初回 smoke 完走。**観察継続**（目安 1〜2 週 · ログ・予測異常監視 · 本番 GO は別合議）。

## 8. compose 再ビルド（追記）

```bash
# 初回（buildx symlink 欠如時）
DOCKER_BUILDKIT=0 docker compose build api frontend && docker compose up -d api frontend

# buildx 修復後（正本）
docker compose up -d --build api frontend
```

| 確認                                         | 結果                                                                               |
| -------------------------------------------- | ---------------------------------------------------------------------------------- |
| `GET /health`                                | `{"status":"ok"}`                                                                  |
| API コンテナ v3 写像                         | `flag=True` · v2 aggressive→`gamble` · v3 aggressive→`aggressive`                  |
| コンテナ内 v3 写像（`uv run python -c ...`） | **pass**（再ビルド後）                                                             |
| buildx 修復後 `docker compose build`         | **PASS**（2026-06-04 · symlink → `/usr/libexec/docker/cli-plugins/docker-buildx`） |

## 9. NAS staging（追記 · O3 §6.2）

| 手順                                                                | 結果                 |
| ------------------------------------------------------------------- | -------------------- |
| ローカル dev PASS 後に NAS へ同期                                   | ✅（オペレータ実施） |
| `docker compose up -d --build`（api / frontend）                    | ✅                   |
| `.env` — `VANGUARD_TACTIC_PROFILE_V2=1` 維持 · prod TOML 差替えなし | ✅（O3 凍結遵守）    |
| 社内 LAN `/pro` — **標準 + 保守 / 分散 / 積極 / 勝負** smoke        | ✅ **正常完了**      |

**NAS 判定**: **PASS** — 初回 staging smoke サイクル完了。

## 10. 次アクション

1. ~~**観察継続**（1〜2 週）~~ → **Operator 本番試用 GO（2026-06-08）** — [`tactic_preset_v3_operator_prod_activation_20260608.md`](./tactic_preset_v3_operator_prod_activation_20260608.md)
2. ~~任意: v2 baseline 再 BT（O3 M6）~~ **完走** — [`tactic_preset_v3_o2_followup_20260604.md`](./tactic_preset_v3_o2_followup_20260604.md)
3. **Phase Q 正式 GO** / **層 C** — **別合議・凍結継続**（Operator 試用は正式 GO ではない）
4. w23 到達後: Doctrine 層 A / P0 は戦術正式 GO より優先（運用正本）

**2026-06-08 更新**: TP-O5 **完了（AUD-12）** · prod TOML 週次同期 · 層 C · **Phase Q 正式 GO** は凍結継続

## 11. 改訂履歴

| 日付       | 内容                                                                                          |
| ---------- | --------------------------------------------------------------------------------------------- |
| 2026-06-04 | 初版 — ローカル dev 機械 smoke · compose ビルドブロッカー記録                                 |
| 2026-06-04 | 追記 — 手動 `/pro` PASS · compose 再ビルド · ローカル dev **PASS**                            |
| 2026-06-04 | buildx symlink 修復 · `docker compose build` / `up --build` 正常化                            |
| 2026-06-08 | 後追い — Operator 本番試用 GO · 当時の `/pro` smoke は **2026-06-04 以降 `/` 根**（301 互換） |
