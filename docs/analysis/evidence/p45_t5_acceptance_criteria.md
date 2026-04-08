# P4-5 T5 受理基準（事前定義・Stage1 格子）

## 1. 目的

`feature-selection-protocol.md` §3.1 の「合格ラインを数値またはチェック項目として事前に記載する」に対応し、**P4-5 の Stage1 8 シナリオ格子**について、採否判断で参照する指標の正本・比較単位・暫定しきい値を 1 箇所に集約する。本書は**研究トラック上の暫定ライン**であり、本番 TOML 変更の最終承認前に運用側で見直してよい。

## 2. 指標の二系統（混同禁止）

| 名称・場所 | 定義 | 主用途 |
| ---------- | ---- | ------ |
| **確定オッズ合成倍率**（`p45_t5_metrics_20260408.md` §3） | 同一 BET 集合に div7 確定オッズを突合し `clip(min,max)×(1−slippage)` で再計算した `return_multiple_confirmed_div7_synth` | 格子セル間の**相対比較**（T-30 報告倍率との比は `ratio 報告/確定` 列） |
| **`roi_proxy_corrected_approx`**（`t5_stage1_correction_factor_summary.csv`） | `correction_factor_estimator` の `roi_confirmed_overlap × correction_factor_conservative`（**重複日付窓**上の近似） | 週次パイプラインの長期 `roi_proxy_corrected` と**定義が異なる**。格子内で「T-30 と確定の比率日次と保守係数」を揃えた補正プロキシとして**相対比較**に用いる |

週次運用の第一級 `roi_proxy_corrected`（長期窓・`methodology-and-metrics.md` §3.1）との**数値同定**は行わない。Stage1 格子の結論を週次に載せる場合は、別途同一戦略で週次レーンを回す。

## 3. ベースラインと証跡コマンド

- **ベースライン run_name**: `unified_opt_best_t67_fsd21`（セル A・本番 TOML 相当）
- **集計コマンド**
  - 確定合成・日次/週次 `n_bets` 分位: `uv run task analysis:p45-t5-collect-metrics`
  - 補正係数バッチ（adapter 生成含む）: `uv run task analysis:p45-t5-stage1-correction-batch`
- **正本 CSV**
  - `artifacts/p45_runs/t5_stage1_confirmed_roi_summary.csv`
  - `artifacts/p45_runs/t5_stage1_correction_factor_summary.csv`

## 4. 暫定受理チェック項目（格子）

以下を**すべて**満たすとき、当該シナリオを「格子段階では却下しない」（Step 4 で**保留から前進**しうる）とする。単一指標のみでの最終採否は行わない（§3.1）。

1. **再現性**: `run_meta.json` に `config_path`・`run.seed`（または同等）が記録され、`p45_step4_adoption_checklist.md` の Git コミット欄が更新されている。
2. **オッズありセル（A・B 系および対応 prev_k）**: ベースライン A の **確定合成倍率**に対し、比較セルの同指標が **相対 −5% 以内**（例: A が 1.154 のとき 1.154×0.95 ≈ 1.096 未満なら「格子段階で要レビュー」）。**前走パイロット**は同一オッズ×expanded セル内の on/off 比較とし、同様に **−3% 以内**を「著しい劣化なし」の目安とする（p10・件数と併記して解釈する）。
3. **オッズなしセル（C・D 系）**: 本番 `[model].include_odds=true` と戦略定義が異なるため、**A/B の絶対 ROI との大小で採用可否を決めない**。受理は「ablation としての内部整合（報告と確定合成の乖離が極端でない、件数がゼロに近くない）」および **運用方針文書での明示**に委ねる。格子の「合格」は、本項を満たす**記録が証跡に残っていること**とする。
4. **下位分位（補助）**: `t5_stage1_confirmed_roi_summary.csv`（および日次/週次分位列）で、ベースライン対比で **日次 `n_bets` の min/p10** や **ISO 週合計の min/p10** が急落していないことを確認する。運用閾値（例: `min_weekly_n_bets_ratio`）は `methodology-and-metrics.md` / 週次手順で固定した値に将来接続する（未固定の間は証跡に「未接続」と記す）。
5. **補正プロキシ**: `roi_proxy_corrected_approx` はセル間で**順位・桁あわせの補助**に用い、単独の go/no-go には使わない。`correction_factor_conservative` が極端に 1 から離れる場合は `summary.json` を開き日次比率のデータ不足を疑う。

## 5. 未実施項目（受理完了の前提）

次を実施するまで、**本番 `features.py` / 本番 TOML の変更は行わない**（`p45_step4_adoption_checklist.md` §3 と同趣旨）。

1. **seed 安定性**: ベースライン TOMLで `run.seed` を複数本振り、§3 の確定合成倍率（および必要なら `roi_proxy_corrected_approx`）の**変動幅**を証跡化する。暫定目安: 倍率の標本標準偏差が **0.02 未満**、または最大最小差が **0.05 未満**なら「格子と矛盾しない」扱いとする（期間・件数を併記）。
2. **期間分割**: `train_start` / `test_end` を 1 本延長・短縮した感度が、採用候補に対し許容範囲内であること（手順は `feature-selection-protocol.md` §3.2）。
3. **メタ主レーン**: `t5_meta_roi_summary.csv` の **`n_bets` 極小**行を主レーン比較に使わない。`meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13.toml` 等と **件数ゲート・`feature_control` 整合**を取ったうえで `run_meta` を再評価する。
4. **運用監査**: `execution-backlog.md` の週次手順に沿い、`recommended_action` / `rollback_reason` / `no_bet_rate` を採用候補変更の前提チェックとする（`feature-selection-protocol.md` §10）。

## 6. 改訂

| 日付 | 内容 |
| ---- | ---- |
| 2026-04-08 | 初版。T5-5 確定合成と Stage1 correction バッチの併記、格子暫定しきい値、未実施 4 項目を明文化 |
