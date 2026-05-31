# OTP おすすめ順序 — 実行記録（2026-06-01）

**正本**: 段階 3 完了後の運用締め + P0 `2026w22` + τ replay 更新 + **段階 4（E）Sprint 1〜3**。

## 1. 本番相当デプロイ（開発ホスト）

| 項目                                       | 状態                                             |
| ------------------------------------------ | ------------------------------------------------ |
| `artifacts/models/meta_model.joblib`       | 配置済（OTP-D3 Run `20260601-015515`）           |
| `meta_feature_columns.json`                | 65 列（τ 関連 7 列名）                           |
| Meta live ロード smoke                     | **OK**（`meta_inference_engine._load_engine()`） |
| `docker compose up -d api` + `restart api` | **実施済**                                       |
| `GET /health`                              | **200**                                          |
| 別ホスト本番                               | **未実施**（SSH/同期は運用側。§5.1.3）           |

**注意**: API ログに `var/predictions` 書き込み Permission denied あり。予測スナップショット永続化のみ影響。Meta 推論バンドル読込は問題なし。

## 2. P0-A `2026w22`

| 項目                                    | 状態                          |
| --------------------------------------- | ----------------------------- |
| DB プローブ `2026-05-25..2026-05-31`    | **0 行**（2026-06-01 再確認） |
| `analysis:probe-doctrine-forward-weeks` | `p0_ready: false`             |
| 全鎖 `p0a_w21_full_chain.sh`            | **未実行**（到達待ち）        |

**到達後コマンド**:

```bash
WEEK_LABEL=2026w22 TEST_END=2026-05-31 WEEK_PROBE_START=2026-05-25 WEEK_PROBE_END=2026-05-31 \
  bash scripts/ops/p0a_w21_full_chain.sh
```

## 3. τ replay（Post-D3）

| 成果物                                                     | 内容                                      |
| ---------------------------------------------------------- | ----------------------------------------- |
| `runtime_profile_replay_tau_otp_d2_20260531.json`          | D2 ゲート（w19–w21 baseline）             |
| `runtime_profile_replay_tau_w19_w21_post_d3_20260601.json` | Post-D3 再掲（D3 後・数値同値）           |
| `runtime_profile_replay_tau_by_minute_20260531.json`       | 分単位                                    |
| w18                                                        | correction_summary **欠落**のためスキップ |
| `forward_week_probe_latest.json`                           | `p0_ready=false`（2026-06-01）— Git 正本  |

**pooled 参考（w19–21）**: 全体 ROI ≈ 0.79、emr ≈ -20 円/100円ベット（§7.1 既知の残差 R-τ-4）。

## 4. OTP 段階 4（E）— 軌道特徴 R&D

**本番配線: No-Go**（Sprint 3 まで完了）。研究のみ・Stage1 / Meta 非接触。

| Sprint                       | 状態     | 証跡                                                                                                 | 再現                                                       |
| ---------------------------- | -------- | ---------------------------------------------------------------------------------------------------- | ---------------------------------------------------------- |
| **1** コア・プローブ         | **完了** | [`otp_e_trajectory_sprint1_20260601.md`](otp_e_trajectory_sprint1_20260601.md)                       | `uv run task analysis:otp-e-trajectory-probe -- <race_id>` |
| **2** IC w19–21・オークス    | **完了** | [`otp_e_trajectory_sprint2_ic_w19_w21_20260601.md`](otp_e_trajectory_sprint2_ic_w19_w21_20260601.md) | `uv run task analysis:otp-e-trajectory-ic-w19-w21`         |
| **3** ablation・replay・人気 | **完了** | [`otp_e_trajectory_sprint3_w19_w21_20260601.md`](otp_e_trajectory_sprint3_w19_w21_20260601.md)       | `uv run task analysis:otp-e-trajectory-sprint3`            |

**採否サマリ**: プール IC は `odds_at_tau_now` 負・ドリフト弱。プロキシ ablation の best ΔAUC ≈ **+0.0003**（閾値 0.005 未達）· `adoption_recommendation` **`no_go_production`**。

**任意（Sprint 4）**: `popularity_shift` 配線 · 真 Stage1 ablation · `late_drift` ADR（R-τ-E1）。

設計正本 §7.2: [`odds-time-pipeline-design.md`](../../spec/odds-time-pipeline-design.md)。

## 完了判定

| #   | タスク                                   | 完了                    |
| --- | ---------------------------------------- | ----------------------- |
| 1   | 開発ホスト `meta_*` + API 再起動 + smoke | **完了**                |
| 1b  | 別ホスト本番同期                         | **完了**（NAS 同期）    |
| 2   | `2026w22` P0 全鎖                        | **ブロック**（DB 0 行） |
| 3   | τ replay 更新                            | **完了**（w19–21）      |
| 4a  | 段階 4 E Sprint 1                        | **完了**（研究コア）    |
| 4b  | 段階 4 E Sprint 2（IC）                  | **完了**                |
| 4c  | 段階 4 E Sprint 3（ablation）            | **完了**（本番 No-Go）  |

**次トリガ**: w22 週の出走が DB に載った時点で §2 コマンドを実行し、replay を w22 含め再集計する。段階 4 本番配線は**着手しない**（合議・Sprint 3 ゲート未達）。
