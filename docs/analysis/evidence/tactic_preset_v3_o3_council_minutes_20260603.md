# 戦術プリセット v3 — Gate O2 三者合議議事録

- council_at: `2026-06-03`
- plan: [`tactic-preset-v3-design-plan.md`](../../history/plans/tactic-preset/tactic-preset-v3-design-plan.md)
- 前提 evidence: [`tactic_preset_v3_post_o2_gate_20260603.md`](./tactic_preset_v3_post_o2_gate_20260603.md) · [`tactic_preset_v3_post_o2_consensus_20260603.md`](./tactic_preset_v3_post_o2_consensus_20260603.md)
- 機械再評価: `artifacts/monitoring/tactic_preset_v3_post_o2_gate.json`（`go_candidate`）

## 1. 合議の目的

Post-O2 再評価（§6.1 Post-O2 **6/6** · H1 · AC **13/13**）を踏まえ、O2-d（**NO_GO**）を上書きし **Gate O2 staging** を正式確定する。本番反映は本合議のスコープ外とする。

## 2. 出席・前提

- 合議形式: チャット上の三者合議（項目別投票）
- データ正本: Post-O2 OOF 再集計 · `preset_backtest_milp.json`（Post-O2 再 BT 済）

## 3. 議決一覧

| ID    | 議題                         | 候補                                 | **決議**                |
| ----- | ---------------------------- | ------------------------------------ | ----------------------- |
| A1–A3 | §6.1 採点基準                | Post-O2 式 / v2 式                   | **Post-O2 採用**        |
| A2    | HHI 構造 waiver              | 採用 / 不採用                        | **採用**                |
| B1–B3 | H2 · pipeline drift (S63-03) | staging ブロッカー / monitoring のみ | **monitoring のみ**     |
| B3    | §6.3 分母                    | S63-01 正本（O2-c 確定）             | **追認（変更なし）**    |
| C3    | staging GO                   | 条件付き GO / full GO / NO_GO / 保留 | **条件付き staging GO** |
| D1–D4 | 本番凍結                     | 継続 / 解除                          | **凍結継続**            |

## 4. Gate O2 正式判定

| 項目              | 結果                                                |
| ----------------- | --------------------------------------------------- |
| **verdict**       | **`gate_o2_conditional_staging_go`**                |
| §6.1 正本         | **Post-O2 合議式**（6/6）                           |
| §6.1 参考         | v2 継承式（3/6）— ブロッカーにしない                |
| H1 参戦最大       | **PASS**                                            |
| AC-01〜13         | **PASS**                                            |
| H2 historical     | **monitoring**（ブロッカーにしない）                |
| S63-03 / M5 drift | **monitoring**（ブロッカーにしない）                |
| **staging GO**    | **可** — dev / 検証環境（NAS 等）で v3 四戦術を試用 |
| **本番 GO**       | **不可** — 別ゲート                                 |

### 4.1 staging 環境の定義（合議で確定）

本プロジェクトにおける **staging** は次の **2 系統**のみとする（顧客向け本番トラフィックの無断切替は含まない）。

| 系統             | 場所                | 用途                                                                             |
| ---------------- | ------------------- | -------------------------------------------------------------------------------- |
| **ローカル dev** | WSL2 開発ホスト     | `uv run` / `docker compose` · Frontend `npm run dev` または compose 内 UI        |
| **NAS**          | LAN 上の NAS ホスト | `docker compose` による API（+ 必要なら Frontend ビルド）再デプロイ · 社内 smoke |

**本番**（O3 合議のスコープ外）: 上記以外の prod 相当トラフィックへの v3 本番 flag 常時 ON · prod TOML 週次同期。

### 4.2 条件付き staging GO の条件（v2 Gate 2 同型）

1. **本番 flag ON 禁止** — `VANGUARD_TACTIC_PROFILE_V2` 削除（TP-O5）も実施しない
2. **層 C `T_preset`** — amendment 4.8 合議は Gate O2 **本番 GO 後**
3. **本番 TOML 週次自動同期なし** — prod ポートフォリオ差替え禁止
4. **staging 観察** — 目安 1〜2 週 · P17 Stage 5 ログ方針と整合
5. **monitoring 継続** — H2 baseline 再生成（M6）· S63-03 は記録のみ
6. **ロールバック** — 問題時は `VANGUARD_TACTIC_PROFILE_V2=0` + UI revert train（O1 §8）

## 5. O2-d からの変更点

| 項目       | O2-d（2026-06-03） | 本合議（O3）          |
| ---------- | ------------------ | --------------------- |
| staging GO | **不可**           | **条件付き GO**       |
| 根拠       | §6.1 v2 式 2/6     | Post-O2 式 6/6 + 合議 |
| 本番凍結   | 凍結               | **凍結継続**          |

## 6. 次アクション（staging = ローカル dev + NAS）

| 優先 | 内容                                            | 状態                                                                                                                                                                  |
| ---- | ----------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1    | ローカル dev + NAS で v3 四戦術 smoke / 観察    | ✅ **初回 smoke 完走**（2026-06-04）— [`tactic_preset_v3_staging_observation_20260604.md`](./tactic_preset_v3_staging_observation_20260604.md) · **観察 1〜2 週継続** |
| 2    | `tactic-preset-v3-design-plan.md` 同期          | ✅                                                                                                                                                                    |
| 3    | 任意: v2 baseline 再 BT（M6）                   | ✅ **2026-06-04** — [`tactic_preset_v3_o2_followup_20260604.md`](./tactic_preset_v3_o2_followup_20260604.md)                                                          |
| 4    | w23 後: Doctrine 層 A / P0 を戦術本番化より優先 | 運用正本                                                                                                                                                              |
| 5    | staging 無障害後 — **本番 ON** は別合議         | —                                                                                                                                                                     |

### 6.1 ローカル dev（WSL2）

1. リポジトリを O3 合議後の HEAD に合わせる（v3 コード · Post-O2 Delta 含む）
2. 品質: `uv run task quality:backend` · `uv run task quality:frontend`（Frontend 変更がある場合）
3. API: `docker compose up -d --build api` または `uv run` で API 起動（チーム慣行に従う）
4. **flag**: `VANGUARD_TACTIC_PROFILE_V2=1`（未設定時は config 既定 ON）— **TP-O5 削除はしない**
5. Frontend: `npm --prefix frontend run dev` または compose 内 UI
6. **smoke**: `/pro` で **標準 + 保守 / 分散 / 積極 / 勝負** 各 1 レース以上 · 旧 snapshot `aggressive` が「勝負（旧:積極）」表示になること
7. 問題時: `.env` で `VANGUARD_TACTIC_PROFILE_V2=0`（ロールバック · コード revert 不要）

### 6.2 NAS

1. ローカル dev smoke **PASS 後**に同期（rsync / git pull — チーム手順どおり）
2. NAS で `docker compose up -d --build api`（Frontend も載せる構成なら `--build` 対象に含める）
3. `.env`: **`VANGUARD_TACTIC_PROFILE_V2=1` 維持** · prod TOML 差替えなし（O3 凍結）
4. 社内 LAN から `/pro` smoke（4 戦術 + 標準）· 必要なら `scripts/monitor_p17_stage5.sh`（legacy 410 等）
5. **観察**: 目安 1〜2 週 · ログ・予測異常なしを記録（evidence は `tactic_preset_v3_staging_observation_*.md` 起票可）

**禁止（両環境共通）**: prod 週次 TOML 自動同期 · 層 C 配線 · `VANGUARD_TACTIC_PROFILE_V2` env 削除。

## 7. 改訂履歴

| 日付       | 内容                                                            |
| ---------- | --------------------------------------------------------------- |
| 2026-06-03 | 初版 — 条件付き staging GO · Post-O2 §6.1 採用                  |
| 2026-06-03 | §4.1 staging = ローカル dev + NAS · §6 手順追記                 |
| 2026-06-04 | §6 優先 1 — ローカル dev + NAS 初回 smoke 完走（evidence 追記） |
