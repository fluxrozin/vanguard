# 戦術プリセット v3 — Operator 本番試用 GO（2026-06-08）

Status: **active（管理者限定 · 観察継続）**  
正本: [`execution-backlog.md`](../../guide/execution-backlog.md) **AUD-26** · [`tactic-preset-v3-design-plan.md`](../../history/plans/tactic-preset/tactic-preset-v3-design-plan.md)

---

## 1. 結論

**Operator UI（`/` · `/race/[id]`）で戦術 v3 を本番 NAS に載せて試用してよい。**

- **対象**: 管理者のみが利用する本番（一般公開ではない）
- **追加 flag 不要**: AUD-12 完了により `VANGUARD_TACTIC_PROFILE_V2` は削除済 · 新予測は常に `tactic_profile_version=v3`
- **Phase Q 正式 GO ではない**: Q7 NO-GO（封印窓 ROI 未達）は維持 · **試用・観察** の位置づけ
- **Release B（admin-only experimental L1）とは別レーン**: 本件は **執行層戦術 Delta** のみ

---

## 2. スコープと禁止事項

| 項目    | 本 GO                                                                                                                          | 禁止・凍結                                        |
| ------- | ------------------------------------------------------------------------------------------------------------------------------ | ------------------------------------------------- |
| UI      | `/race/[id]` の **3 択**（標準 / 利益最大 / 別券種）— Phase T U4 本線 · [`webui-guide.md`](../../spec/webui-guide.md) §9.4.5.1 | `/pro/*` 復活 · 保守/分散/積極の live 選択（422） |
| 実行    | `StandardRuntimeProfile` + `TacticDelta`                                                                                       | prod 週次 TOML 自動差替                           |
| 観察    | AUD-26 forward 1〜2 週                                                                                                         | Phase Q 封印窓を採用根拠にしない                  |
| 試験 UI | `NEXT_PUBLIC_TRIAL_PRESET_UI=1` 時のみ +2（堅実 · 参戦L4）— **本番 NAS では通常 OFF**                                          | 試験枠を本番推奨にしない                          |

---

## 3. 前提（コード）

| 項目                                      | 状態                       |
| ----------------------------------------- | -------------------------- |
| AUD-12 `VANGUARD_TACTIC_PROFILE_V2` 削除  | ✅ 2026-06-08              |
| legacy `build_single_race_option_presets` | ✅ 削除（`daf44f3`）       |
| `ProRaceTacticField`                      | ✅ `/race/[id]` に常時表示 |
| `/pro/*`                                  | 301 → `/` 根（2026-06-04） |

---

## 4. NAS 反映手順

開発ホストで main を push 済みであること。NAS 上のプロジェクトパスを `PROJECT_PATH` とする。

```bash
# NAS 上
cd "${PROJECT_PATH}"
git pull --ff-only
bash scripts/deploy/deploy-vanguard.sh "${PROJECT_PATH}"
```

または compose のみ:

```bash
docker compose up -d --build api frontend
curl --fail -s "http://127.0.0.1:${VANGUARD_UI_PORT:-8000}/health"
```

---

## 5. 機械 smoke

**開発ホスト（デプロイ前）**:

```bash
uv run task app:smoke-tactic-preset-v3-staging
```

**NAS（デプロイ後 · コンテナ内）**:

```bash
docker compose exec api uv run python scripts/smoke_tactic_preset_v3_staging.py
```

**一括（開発ホスト）**:

```bash
bash scripts/ops/tactic_v3_operator_prod_activation.sh
```

---

## 6. 目視確認（1 レース × U4 本線 3 戦術）

> **改訂（2026-06-25）**: Phase T U4（2026-06-11）以降、本番 Operator UI は **3 択** のみ。旧 §6 の「標準 + 保守/分散/積極/勝負（5 択）」は **実施不可** — [U4 closure](./phase_t_u4_lane_closure_20260611.md) · [`webui-guide.md`](../../spec/webui-guide.md) §9.4.5.1

1. `https://keiba-lab.com/` に管理者でログイン
2. 開催日 → レース → `/race/[race_id]`
3. 戦術を **標準 → 利益最大 → 別券種** と切替（画面上の **3 ボタンすべて**）
4. 各切替のあと **予測実行** し、応答 snapshot に `tactic_profile_version: "v3"` があること
5. （任意）v2 保存 snapshot の `aggressive` は **「勝負（旧:積極）」** 表示のまま（後方互換）

**本線外（UI 非表示 · API 422）**: `conservative` · `diversify` · `aggressive` — BT 参照用のみ。目視で切替確認 **不要**。

**機械 smoke**（§5）はバックエンド 4 Delta プロファイルの解決を検証する。UI ボタン数とは独立である。

---

## 7. ロールバック

| 段階     | 手順                                                       |
| -------- | ---------------------------------------------------------- |
| 即時     | git でデプロイ前コミットに戻し `deploy-vanguard.sh` 再実行 |
| 戦術のみ | UI で **標準** 固定運用（コード変更不要）                  |

---

## 8. 観察 KPI（AUD-26）

| KPI      | 目安                                                       |
| -------- | ---------------------------------------------------------- |
| 期間     | 1〜2 週（forward）                                         |
| 記録     | 戦術別 bet / ROI / NO_BET 率（週次メモ）                   |
| 停止条件 | 想定外の資金膨張 · 同一レースで戦術切替バグ · API 5xx 増加 |

証跡追記先: 本ファイル §9 または `tactic_preset_v3_staging_observation_*.md` へ日付付き追記。

---

## 9. 実施ログ

| 日付       | 実施者 | 内容                                                       | 結果                                                                                                                                                                    |
| ---------- | ------ | ---------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 2026-06-08 | —      | Operator 本番試用 GO 宣言 · ops スクリプト追加             | 文書化完了 · NAS 反映は運用者実施                                                                                                                                       |
| 2026-06-23 | —      | AUD-26 チェックポイント（約 2 週）· 機械 smoke PASS        | [`tactic_preset_v3_operator_observation_20260623.md`](./tactic_preset_v3_operator_observation_20260623.md)                                                              |
| 2026-06-23 | —      | §3 即時タスク再確認 · 機械 smoke PASS                      | [`tactic_preset_v3_operator_observation_20260623_batch2.md`](./tactic_preset_v3_operator_observation_20260623_batch2.md)                                                |
| 2026-06-25 | —      | §6 · §2 UI を U4 **3 択** に改訂（旧 5 択手順は obsolete） | 本節 §6 · [`operations-guide.md`](../../guide/operations-guide.md) §3.1.2                                                                                               |
| 2026-06-25 | 運用者 | **NAS 目視** — §6 改訂（1 レース × 3 戦術 · v3 確認）      | ✅ PASS — [`tactic_preset_v3_operator_observation_20260625_nas.md`](./tactic_preset_v3_operator_observation_20260625_nas.md)                                            |
| 2026-06-25 | —      | AUD-26 **週次 KPI** メモ · 機械 smoke PASS                 | [`tactic_preset_v3_operator_observation_20260625_weekly.md`](./tactic_preset_v3_operator_observation_20260625_weekly.md)                                                |
| 2026-07-09 | —      | AUD-26 週次 KPI（w26）· CAL-LIVE-1 リンク                  | [`tactic_preset_v3_operator_observation_20260709_weekly.md`](./tactic_preset_v3_operator_observation_20260709_weekly.md)                                                |
| 2026-07-17 | —      | AUD-26 週次 KPI（w27）· smoke PASS · CAL-LIVE round2       | [`tactic_preset_v3_operator_observation_20260717_weekly.md`](./tactic_preset_v3_operator_observation_20260717_weekly.md)                                                |
| 2026-07-29 | —      | AUD-26 週次 KPI（w29/w30）· smoke PASS · CAL-LIVE r3/r4    | [`tactic_preset_v3_operator_observation_20260729_weekly.md`](./tactic_preset_v3_operator_observation_20260729_weekly.md)                                                |
| 2026-08-15 | —      | 戦術別 KPI 影集計手順追加 · w30–w32 初回 · smoke PASS      | [`aud26_tactic_weekly_kpi_procedure_20260815.md`](./aud26_tactic_weekly_kpi_procedure_20260815.md) · [週次](./tactic_preset_v3_operator_observation_20260815_weekly.md) |
| 2026-08-19 | —      | AUD-26 週次 KPI（w31–w33 影）· smoke PASS                  | [`tactic_preset_v3_operator_observation_20260819_weekly.md`](./tactic_preset_v3_operator_observation_20260819_weekly.md) · [batch B](./ops_weekly_batch_b_20260819.md)  |
