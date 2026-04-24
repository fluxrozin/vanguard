# 戦略とロードマップ（統合版）

## 戦略方針

本書は中長期方針・判定基準・同期ルールの正本とする。直近作業キューは `docs/guide/execution-backlog.md` を正本とする。**Layer1（能力予測）と Decision（買い判断）の分離・タイムトラベル防止**のデータ契約は [`layer1-decision-layer-spec.md`](../spec/layer1-decision-layer-spec.md) を参照する（既定禁止リスト: `configs/layer1_pure/banned_feature_columns.json`）。

**開発主軸（優先リソース）**: 上記仕様に沿い、**Layer1 純粋レーンの拡張・禁止リストの保守・Decision の設計・実装**を先に進める。特徴量選択・メタ鎖・週次 P0 は運用品質のゲートとして継続する。**確定後オッズや市場代理を Layer1 学習行列に直接混ぜる変更**は、当該仕様の §3・§4 と `feature-selection-protocol.md` の合議・手順を先に満たすこと。**メタ入力に市場由来列を足す変更**は [`meta_market_column_boundary_20260423.md`](../analysis/evidence/meta_market_column_boundary_20260423.md) を満たすこと。

**Layer1 純粋・前走 ON のオフライン研究（P0 外）**: メタ行恒等（H1）・§8.1 ablation・観測フラグ（H5）・シード感度（H6/H7）・`interval_days` 除外（H8）・前走スカラー **3 列の単列除外（H9〜H11）**・**負荷ブロック除外（H12）**・**Tier2 除外（H13）**・**クロスブロック ON（H14）**・**種牡 PiT 成績 ON（H15・`include_sire_stats=true`）**・**合成特徴 ON（H16・`include_synthetic=true`・禁止列下の実効3列）**・**DM/TM マイニング（H17・`include_mining_predictions`+`include_mining`）**・**拡張統計列（H18・`include_expanded`）**などは [`a2_prev_research_hypotheses_and_h1_verify_20260424.md`](../analysis/evidence/a2_prev_research_hypotheses_and_h1_verify_20260424.md) を正本とする。正本 TOML の採否は [`a2_prev_scalars_layer1_pure_r1_20260423.md`](../analysis/evidence/a2_prev_scalars_layer1_pure_r1_20260423.md) **§8.5**。

### North Star

1. 再現可能性: 実行時点で利用可能な情報のみを使用すること
2. 収益性: `roi_proxy_corrected >= 1.00`
3. 生存性: `max_drawdown >= -0.20`（単券種）/ `>= -0.30`（複合・**8 券種へ枠連重みを載せた後も当面この帯で監視**し、帯の改定は [`p42_t2_6b_adoption_gate_numeric_closure_20260411.md`](../analysis/evidence/p42_t2_6b_adoption_gate_numeric_closure_20260411.md) の手順で合議する）
4. 安定性: seed・期間・券種差分で崩壊しないこと
5. 運用性: Web UI/CLI の双方で週次運用を再現可能であること

### 凍結項目

- 調教タイム系特徴量
- 実ブローカ発注 API

## 現在地（2026-04-19 更新）

### サマリ

- Stage1 は推論バンドル化と整合テストを完了している
- 第2段メタは rollback 判定 2 段階化後、`shrink` を含む継続監視フェーズである
- M3（連系拡張・**API は 8 券種**に `frame_quinella` を含む。**2026-04-11** 本番 `best_portfolio_config.toml` に **`w_frame_quinella > 0`** を反映）は Phase 1〜3 と a4-compare を完了し、本番設定へ反映済みである
- M1 は hard gate を撤回し、soft monitor 運用へ移行済みである（**M1〜M3・M5 のマイルストーン完了**は [`m1_m5_product_ops_milestone_closure_20260411.md`](../analysis/evidence/m1_m5_product_ops_milestone_closure_20260411.md) を参照）
- バックテスト・週次入力のカレンダー端を **2026-03-29** まで延長し、**DB `data_division='7'` 由来の確定オッズ**を strict（`confirmed_missing=0`）で再エクスポートしたうえで、Stage1・メタデータセット・メタ再学習（primary / stepe）を再整合した
- 多週 shadow 監査の **CLI 省略時既定**を **2026w06〜w14**（9 週）とし、同レンジでの比較レポート上は **候補(維持可)** 等の判定を確認した（単週のみの劣化は `build_shadow_weekly_comparison_report` の閾値解釈に従う。先頭週は `predictions_meta.csv` の日付端に依存し、`operations-guide.md` §3.6 を参照）

### 直近で確定した運用事実

1. 週次実行は `period.test_end` と `week_label` の整合を事前検証する運用へ移行した
2. `2026w13` 再実行で `latest_rollback_status=warn`、`recommended_action=shrink` を確認した
3. `w01-w12` 再評価で `stop` 連鎖が解消した
4. `single_race_opt` は監査ログ標準化と段階導入準備を完了した（**P2-6 完了**。**P2-7** の Step5 は週次・任意頻度の運用証跡であり、`execution-backlog.md` **P2-7.1** を正本とする）
5. 確定オッズは `scripts/export_confirmed_odds_for_predictions.py`（`analysis:export-confirmed-odds-for-predictions`）で predictions キー全体をカバーし、`--strict` で欠損ゼロを検証する
6. **2026w12 / w13** の週単体では戦略上の BET はあるが **的中がなく `roi_confirmed = 0`** となり、補正係数のポイント推定が **NaN** になる（実装上妥当。詳細は `operations-guide.md` §3.7）
7. 単体レース実験の **期待対実現・連系決済**は `optimization-design.md` §6.3、`analysis:export-settlement-payouts-supplement`、および `analysis:single-race-opt-experiments` の `--with-settlement` / `--settlement-payouts-csv` に集約した
8. **新週待機中 (P0-B)** の手順・rollback 表・任意方針は `execution-backlog.md` の P0-B 節に集約した（`status_snapshots/` の README 参照）
9. **枠連の本番ポートフォリオ採用（2026-04-11）**: `artifacts/portfolio_opt/best_portfolio_config.toml` に **`w_frame_quinella > 0`** 等を反映。契約・進捗の英覧は `docs/spec/api-and-data-contract.md` **§5.3**、タスク正本は `docs/spec/future-work-track.md` **§4**。**API** は `_portfolio_params_cache` のため **設定変更後は再起動**が必要な場合がある（`feature-selection-protocol.md` §3.4 E）
10. **新週到達軽確認（2026-04-16）**: DB `load_race_entries` にて **ISO 週 2026w16（2026-04-13〜19）は 0 行**（未到達）。主レーン用 c02 メタ CSV の **`race_date` 最大は 2026-04-12**。**2026w16 の P0-A** はデータ到達後に `execution-backlog.md` P0-B.1 の鎖を実施する（証跡: [`p26_week_arrival_probe_20260416.md`](../analysis/evidence/p26_week_arrival_probe_20260416.md)）

### 残タスク（優先度順の目安）

直近キューの正本は `docs/guide/execution-backlog.md` とする。ここでは戦略レベルの抜けのみ列挙する。

1. **新週到達後**: **現在テンプレは 2026w16**（`execution-backlog.md` P0-B.1）。DB・メタ CSV に当該週が現れたあと、`confirmed_odds` の追記要否、週次パイプライン（必要なら `test_end` 延長鎖）、`recommended_action` / `rollback_reason` の確認
2. **任意・仕様（記録済み）**: 補正係数 NaN 週は **補正対象外**・前週の暗黙適用禁止を既定とする（`execution-backlog.md` P0-B.3、`operations-guide.md` §3.7.1）
3. **任意・監査（記録済み）**: ゲート付き shadow は **必要時のみ**（設定変更後・新週初回・調査時）。平常は軽量監査（`execution-backlog.md` P0-B.3）
4. **P2/P3 の正本整理（2026-04-11）**: **P2-6 完了**。**P2-7** は Step5（運用証跡）のみ残す（`execution-backlog.md` **P2-7.1**）。**P3-4** は第2波バッチ完了・主系据え置き。**P3-5** の運用採用は **P3-6 まで完了**、単一モデル純化は任意。**P3-3** は **30+ 帯 `0.03` 維持でトラック完了**（`slippage-30plus-recalibration-20260330.md` §6）
5. **中長期（P4・P5）**: **2026-04-11** 時点で **P4-1〜P4-5 のトラックはいずれも完了**（`future-work-track.md`・`p44_p45_p4_track_closure_20260411.md`）。**2026-04-19** に **P5-1（異種モデルアンサンブル）**を新設 — GBDT 族の logloss 不変を踏まえ、Ridge / ExtraTrees / MLP（PyTorch）を Layer 1 に加えた OOF スタッキングを研究する（`future-work-track.md` §8）。キューは `execution-backlog.md` の P5 を参照する
6. **プロダクト計画（M1〜M3・M5）**: **2026-04-11** に **マイルストーン完了**を証跡化した（[`m1_m5_product_ops_milestone_closure_20260411.md`](../analysis/evidence/m1_m5_product_ops_milestone_closure_20260411.md)）。**T3-5** は変更時の spec 同期義務であり単発完了型ではない（同証跡 §7・`future-work-track.md` §5.3）

## フェーズ計画

### M0 基線固定（完了）

- 採用ゲート指標の文書同期を維持する
- 週次成果物の再生成可能性を維持する

### M1 単勝運用安定化（マイルストーン完了・2026-04-11）

- **マイルストーン**: hard gate 撤回・soft monitor・seed 頑健性（O1）まで完了した（根拠: [`m1_m5_product_ops_milestone_closure_20260411.md`](../analysis/evidence/m1_m5_product_ops_milestone_closure_20260411.md) §3、`operations-guide.md` §7.1 O1）
- **運用継続**: ローリング指標・週次 JSON の監視は **P0 / P1**（`execution-backlog.md`）に従う

### M2 最低券種セット運用（マイルストーン完了・2026-04-11）

- **マイルストーン**: `win/show/wide` の同一監査方式と券種別 no-bet 可観測性（O2）まで完了（同証跡 §4）
- **運用継続**: 週次記録テンプレ（`operations-guide.md` §7.2）と P0

### M3 連系券種と API 8 券種（マイルストーン完了・2026-04-11）

- **マイルストーン**: API **8 `BetType`**・本番枠連重み・EV/DD 運用境界（O3）まで完了（同証跡 §5）。週次メタ・M3 校正の**主軸**は従来の連系＋単勝複勝のままとし、枠連専用校正は任意である
- **運用継続**: **各新週到達後**の P0-A で `recommended_action != stop` を確認する（`execution-backlog.md`「運用ポリシー」。未到達週の空監査は不要）

### M5 Web UI 完全運用化（マイルストーン完了・2026-04-11）

- **マイルストーン**: レース単位の予測・ジョブ復元・監査表示・`/monitoring` による週次閲覧（O5）まで完了。週次パイプラインは **CLI 正本**（`webui-guide.md` §7.8）（同証跡 §6）
- **運用継続**: API/契約変更時の `webui-guide.md` §6 同時更新とデプロイ後 smoke

### M6 中長期拡張（P4 トラック完了・2026-04-11）

- **M6-1**: P4-1 多モデルアンサンブル（LGBM 主軸 + XGBoost + CatBoost）と**オフライン**合成比率探索（**旧 P2-4 の CatBoost 脚・バンドル課題を包含**）。**2026-04-11** に **P4-1 トラックを完了**（`future-work-track.md` §3.3・`p41_p4_1_track_closure_20260411.md`）。**週次での比率自動セレクタ**は未着手（M6-1 フォローまたは別計画）
- **M6-2**: P4-2 JRA **8 券種**を第一級に据えた推奨・最適化。**2026-04-11** に **P4-2 トラック完了**（`future-work-track.md` §4.3）
- **M6-3**: P4-3 再学習プロトコルのチェックリスト化とバッチ化（`operations-guide` §5.0）。**2026-04-11** に **P4-3 トラック完了**（同書 §5.4・**T3-5** は横断継続義務）
- **M6-4**: P4-4 テキスト特徴の**列単位** ablation / 採否。**2026-04-11** に **P4-4 トラック完了**（`future-work-track.md` §6.3・`p44_p45_p4_track_closure_20260411.md`）
- **M6-5**: P4-5 特徴量選択の全面見直し（Stage1 + メタ）。**2026-04-11** に **P4-5 トラック完了**（`future-work-track.md` §7.3・`feature-selection-protocol.md`。**T5-8** は任意）
- **M7-1**: P5-1 **異種モデルアンサンブル**（LGBM + 線形 + バギング木 + MLP の OOF スタッキング）。**2026-04-19** に新設。GBDT 族のアンサンブルは logloss 不変のため棚上げし、**帰納バイアスの異なるモデル**で多様性を確保する研究に転換。PyTorch 導入済み。Phase A（基盤検証）→ B（NN 高度化）→ C（時系列特徴抽出）の段階実施（`future-work-track.md` §8）

詳細は `docs/spec/future-work-track.md` を正本とする。

## 優先度バックログ（P0〜P4）

本節は分類を固定する。実施順は `docs/guide/execution-backlog.md` を正本とする。

### P0（最優先）

**新週データ到達後**に限り、以下を完了する（詳細は `execution-backlog.md`「運用ポリシー」）。

1. 新週到達後の週次再実行（`run-weekly-pipeline` 等）
2. `recommended_action` / `rollback_reason` / no-bet 理由確認
3. `weekly_summary` / `progress.json` 更新確認

### P1（監査・深化・オンデマンド）

カレンダー週ごとの定例完了を**義務付けない**。新週未到達週の検証はバックテスト・感度を主とする（`execution-backlog.md` と同旨）。

1. 必要時の週次パイプライン再実行（通常は P0 に包含）
2. 多週 shadow 監査または同等の履歴比較
3. メタ再学習
4. 閾値/合議確認

### P2（運用強化）

1. 多モデルアンサンブル（LGBM 主軸 + XGBoost・CatBoost・**合成比率最適化**）は **P4-1** に集約した（旧 P2-4 の CatBoost 単脚ログは `execution-backlog.md` 詳細実施ログを参照）
2. `single_race_opt` 運用仕上げ（**P2-6 完了**・2026-04-11 正本同期）
3. `single_race_opt` 専用予測モデル再最適化（**P2-7**）: Step1〜4・オフライン検証は完了。**Step5** は段階導入の運用証跡（`execution-backlog.md` **P2-7.1**）
4. 再開条件:
   - `rollback_*_streak` が stop 条件へ再遷移しないこと
   - 運用を再開する各**新週**で `recommended_action != stop` であること

### P3（研究）

1. 距離区分の精緻化（P3-2）
2. 30+ オッズ帯スリッページ再調整（**P3-3 トラック完了**・2026-04-11。継続監視は週次監査に委ねる）
3. 全カラム探索 第2波（**P3-4**）: バッチ完了・**主系昇格は保留**（詳細は `execution-backlog.md`）
4. 蒸留・単一モデル化（**P3-5**）: **運用採用ラインは P3-6 まで完了**。単一モデル全面代替と pure-student 純化は未達／No-Go、**任意の研究ペンディング**
5. 可変重み + 監査強化（**P3-6 完了**）

### P4（中長期・設計拡張）

1. P4-1 〜 P4-5 の内容は `docs/spec/future-work-track.md` を正本とする（**2026-04-11** 全トラック完了。フォローは同書 §3.3・§6.3・§7.3 のスコープ外・任意項を参照）
2. 実施順は運用安定（P0〜P2）を優先し、研究（P3）とリソース競合する場合は合議で隔週化する

## 採用ゲート

### 共通ゲート

- `roi_proxy_corrected >= 1.00`
- `max_drawdown >= -0.20`（単券種）/ `>= -0.30`（**複合ポートフォリオ**。API は **8 `BetType`**・本番 **`best_portfolio_config.toml` に枠連の生重みあり**（2026-04-11）。帯の見直しは [`p42_t2_6b_adoption_gate_numeric_closure_20260411.md`](../analysis/evidence/p42_t2_6b_adoption_gate_numeric_closure_20260411.md) の手順で合議する）
- `n_bets >= 150`
- seed/期間差分で崩壊しないこと

### 券種別ゲート（要約）

- `win`: 回転率と安定性を重視
- `show`: 下方耐性を重視
- `wide`: 共起リスクと点数制約を重視
- `frame_quinella`（枠連）: **枠番ペア**・DB `quinella_bracket`・閾値・重みは **`best_portfolio_config.toml`**（`api-and-data-contract.md` §5.3）
- 連系券種（馬連・馬単・三連系）: tail risk と集中リスクを重視

### 運用 SLO/停止条件（要約）

- 日次停止（損失率、連敗）
- 補正係数ドリフト（warn/stop 二段階）
- 週次停止（連続母数不足、DD 悪化、見送り率連続超過）
- 復旧は自動解除せず、原因・是正・再実行結果を必須記録とする

## 成果物契約

常時更新対象は以下とする。

1. 設定: `configs/backtest/*.toml`
2. 実行メタ: `run_meta.json`, `progress.json`
3. 比較結果: `weekly_comparison.csv/.md`, `shadow_comparison/*.csv/.md`
4. 文書: `strategy-and-roadmap.md`, `execution-backlog.md`, `operations-guide.md`, `system-design.md`, `docs/spec/api-and-data-contract.md`（券種・ポートフォリオ契約）, `docs/spec/optimization-design.md`, `docs/spec/methodology-and-metrics.md`, `docs/spec/future-work-track.md`（P4 タスク正本）, `docs/README.md`

## 運用準備チェック

### T67 主レーン準備

1. 週次主レーンは `meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13.toml` を基準とする（週次テンプレ・P0-B.1 の正本は [`execution-backlog.md`](execution-backlog.md)。**履歴**: 2026-03-24 合議（D1）では `meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1.toml` へ切替済み）
2. `phase2_unlock_min_bets` は 150 を基準とする
3. `run_meta.json` と `mvp_weekly/<week>.json` で gate 判定の整合を確認する

### トラック別実行手順（A-1〜D）

#### A: メタデータセットを T67 第1段へ整合

1. **A-1** `unified_opt_best_t67_fsd21.toml` で `predictions.csv` を生成する
2. **A-2** `build_meta_dataset` で `t67_fsd21_aligned_dm_tm_burden_split_odds.csv` を再生成する
3. **A-3** メタ設定の `[data] input_path` を T67 整合 CSV へ差し替える
4. **A-4** `meta_model_optimizer` と `meta_model_runner` を再実行し、採用判定を確認する

#### B: 第1段推論の運用接続

1. **B-1（近似）** `unified_opt_best_t67_fsd21_stage1_export.toml` で `artifacts/models/stage1_*` を再生成する（`ranking_aux_mode=none`。バックテスト正本 A0 とは予測分布が一致しない）
2. **B-2（本番同等）** `unified_opt_best_t67_fsd21.toml` で `profitability_runner` を完走し、`stage1_ranker.joblib` / `stage1_ranking_aux.json` を含む `stage1_*` を `artifacts/models` に書き出す。`inference_engine` は両ファイルが揃うと補助ブレンドを有効化する
3. `VANGUARD_MODELS_DIR` と API/コンテナの参照先を一致させる

**B-1 から B-2 へ移す具体手順**（チェックリスト・コマンド順）は **`operations-guide.md` §5.1.4** を正本とする（第1段のみ先に揃える／メタまで同じ `predictions` で揃える場合の分岐を含む）。

#### C: 週次パイプライン接続

1. `analysis:run-weekly-pipeline` に T67 主レーン TOML を渡して週次実行する
2. primary が停止する週は `--continue-on-primary-stop` を利用し、shadow 比較まで同一実行で完走させる
3. 比較結果を `artifacts/monitoring/mvp_weekly/shadow_comparison/` へ保存する

#### D: 正本同期

1. 採用した `input_path` と `run-config-path` を guide/spec の正本へ反映する
2. 週次判定と変更理由を evidence に 1 枚で記録する

### ガードレール運用

1. `rollback_guardrail_streak` の stop 再遷移有無を、**新週到達ごと**の運用出力で監視する
2. 運用を継続する各**新週**で `recommended_action != stop` を維持する（`execution-backlog.md`「運用ポリシー」）
3. `guardrail_reasons` と `no_bet_rate` を同時監査する

### single_race_opt 段階導入

1. `selector_mode`、`objective_score`、`gate_reasons` を監査する
2. `dynamic_blend_monitoring` の選定可否と重みを記録する
3. 週次 shadow で `additional_stop_weeks<=0` を維持する

## フェーズ整合

### Phase D 整合方針

1. 第1段（profitability）と第2段（meta）の目的指標差を明示したうえで判定する
2. オッズ帯整合のみの研究レーンと本番主レーンを混同しない
3. 週次運用判定は単週ではなく複数週比較で判断する（新週未到達週はバックテスト・感度で補う。`execution-backlog.md`「運用ポリシー」）

### Phase D 実行結果（D-1〜D-3）

1. **D-1** `meta_model_weekly_phase_d_t67_odds_alignment.toml` 実行では `roi_proxy_corrected` が約 0.876 で、ガードレール発火が継続した
2. **D-2** `meta_model_optimizer_phase_d_t67_odds_fixed.toml`（12 trial）では最良試行でも `best_roi_corrected` が約 0.916 で、採用ゲート未達であった
3. **D-3** `meta_model_weekly_phase_d_t67_reopt_from_optimizer_v1.toml` 反映後も `roi` は約 0.915 で、改善は限定的であった
4. 解釈として、`profitability_runner.ev_thresholds` と `meta_model_runner.strategy.thresholds` は尺度が異なるため、単純コピーでは整合しない
5. 2026-03-24 合議（D1）で主レーンは `meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1.toml` に切替済みであり、Phase D 狭帯レーンは研究履歴として扱う。**現行の週次 primary は `meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13.toml` に整理済み**（本節「T67 主レーン運用判断」および [`execution-backlog.md`](execution-backlog.md) P0-B.1）

### 研究レーンと本番レーンの扱い

- 研究レーン: 整合検証、感度確認、制約切り分け
- 本番レーン: `recommended_action` を含む運用ゲートを満たす設定のみ
- 切替時は `guide/spec` の同時更新を必須とする

## 次担当への最短導線

1. `docs/guide/execution-backlog.md` を開き、P0/P1 の未完項目から着手する
2. `docs/guide/operations-guide.md` を開き、該当週の実行コマンドと停止条件を確認する
3. 本書の `フェーズ計画` と `採用ゲート` を確認し、実施タスクの位置づけを明確化する
4. 実行後は `artifacts/monitoring/mvp_weekly/` と `progress.json` を更新し、`execution-backlog.md` へ判定ログを転記する

### 正本同期ルール

以下を変更した場合は、関連文書を同時更新すること。

1. 券種範囲
2. 評価指標
3. 停止条件
4. フェーズ判定

同時更新先:

- `docs/guide/strategy-and-roadmap.md`（本書）
- `docs/guide/execution-backlog.md`
- `docs/guide/operations-guide.md`
- `docs/spec/system-design.md`
- `docs/spec/optimization-design.md`
- `docs/spec/methodology-and-metrics.md`
- `docs/spec/future-work-track.md`（中長期タスクの追加・完了時）
- `docs/README.md`

### T3-5（継続義務）の索引

券種・指標・停止条件・ポートフォリオ重み・再学習パイプライン境界に触れる変更のたびは、上記リストと `docs/spec/future-work-track.md` §5.3 を満たすこと。チェック項目の一覧索引は [`docs/analysis/evidence/m6_followup_closure_20260410.md`](../analysis/evidence/m6_followup_closure_20260410.md) §3 を参照する。

## 補足履歴（転記統合）

### 時系列経緯（要約）

- **2026-03-21**: 統合最適化 Phase5 を完了し、Trial 67/82 を比較した
- **2026-03-22**: seed 頑健性検証により Trial 67 を主軸採用とした（Trial 82 は `UNSTABLE`）
- **2026-03-23**: T67 整合メタデータセット再構築と週次 shadow 検証を実施した
- **2026-03-24**: 合議 D1 により、週次主レーンを `meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1.toml` へ切替した
- **2026-04-24**: 文書上の週次 primary を `meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13.toml` に統一（D1 の `v1` は履歴として維持）。[`execution-backlog.md`](execution-backlog.md) P0-B.1・再現コマンド節と整合
- **2026-04-24**: Layer1 純粋・前走 ON のオフライン研究仮説 **H1〜H11** を [`a2_prev_research_hypotheses_and_h1_verify_20260424.md`](../analysis/evidence/a2_prev_research_hypotheses_and_h1_verify_20260424.md) に集約（P0 外）。本書「戦略方針」に短い索引を追加
- **2026-04-23**: 同索引に **H12**（`include_burden=false`・§8.1 行 7）を追記
- **2026-04-23**: 同索引に **H13**（`tier2=false`・§8.1 行 8）を追記
- **2026-04-23**: 同索引に **H14**（`include_cross=true`・§8.1 行 9）を追記
- **2026-04-24**: 同索引に **H15**（`include_sire_stats=true`・§8.1 行 10）を追記
- **2026-04-24**: 同索引に **H16**（`include_synthetic=true`・§8.1 行 11）を追記
- **2026-04-24**: 同索引に **H17**（マイニング・§8.1 行 12）を追記
- **2026-04-24**: 同索引に **H18**（`include_expanded`・§8.1 行 13）を追記
- **2026-04-24**: [`execution-backlog.md`](execution-backlog.md) **「P0 以外の前進キュー」**に **仕様横断・棚卸し**を記録（P0 外作業の区切り。索引は同日一括前進で **H1〜H18** まで拡張 — 同書 **「2026-04-24 一括前進」**・**P0 以外の前進キュー** 表を正本）
- **2026-03-30**: 当時 **7 `BetType`** の a4-compare 確定、`best_portfolio_config.toml` を本番反映した（**2026-04-11** に **枠連**を **8 券目**として本番配分へ追加）
- **2026-03-31**: rollback 2段階化適用後、`recommended_action=shrink` を確認し、`stop` 連鎖解消を確認した

### T67 主レーン運用判断（固定事項）

1. 週次主レーンは `meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13.toml` を基準とする（週次テンプレ・P0-B.1 の正本は [`execution-backlog.md`](execution-backlog.md)。**履歴**: 2026-03-24 合議（D1）では `meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1.toml` へ切替済み）
2. `phase2_unlock_min_bets = 150` を運用基準とする
3. 解除判定は、運用を継続する各**新週**で `recommended_action != stop` であることの確認で行う
4. 旧主レーン（T503）は shadow 監査用に維持する

### T67 整合レーン実行ログ（数値転記）

1. T67 整合メタ CSV + burdon レーン実行では `best_roi_proxy_corrected ≈ 1.121` を確認した
2. 同一データ 15 trial 再最適化の最良試行は `ROI（修正後）≈ 1.226`、`n_bets=154` であった
3. reopt runner 再実行では `best_roi_proxy_corrected ≈ 1.221` を確認した
4. `phase2_unlock_min_bets=150` 緩和後の再生成（`20260323-175217`）で `phase2_unlock_ready=true` を確認した
5. 旧 `phase2_unlock_min_bets=250` 実行分は `phase2_unlock_ready=false` のまま残るため、判定更新は再実行結果を正本とする

### 再現コマンド（主要）

#### 1) Stage1 正本系バックテスト

```bash
uv run python -m vanguard.analysis.profitability_runner \
  --config configs/backtest/unified_opt_best_t67_fsd21.toml \
  --output-root artifacts/backtest
```

#### 1b) 確定オッズ CSV（DB `data_division='7'`、厳密）

`predictions.csv` の `(race_id, horse_number)` 全集に対し JV 確定寄りオッズのみを結合する。`--strict` で欠損ゼロを検証する（`build_meta_dataset` の `confirmed_missing` を 0 にする）。

```bash
uv run task analysis:export-confirmed-odds-for-predictions -- \
  --predictions-path artifacts/backtest/unified_opt_best_t67_fsd21/<RUN>/predictions.csv \
  --output-path artifacts/confirmed_odds/full_confirmed_odds_t67_run_20260407_test_end_20260405.csv \
  --strict
```

primary / stepe の第1段が同一キー集合（127796 行）のときは、1 本の CSV を両方の `build_meta_dataset --confirmed-odds-source` に共用できる。

#### 2) メタデータセット再構築（T67 整合）

```bash
uv run python -m vanguard.analysis.build_meta_dataset \
  --predictions-path artifacts/backtest/unified_opt_best_t67_fsd21/<RUN>/predictions.csv \
  --config configs/backtest/unified_opt_best_t67_fsd21.toml \
  --output-path artifacts/meta_dataset/t67_fsd21_aligned_dm_tm_burden_split_odds.csv \
  --odds-snapshot t6 \
  --partial-predictions-odds-fallback \
  --confirmed-odds-source artifacts/confirmed_odds/full_confirmed_odds_t67_run_20260407_test_end_20260405.csv \
  --return-clip-max 20.0
```

shadow（stepe）用メタ CSV も同じ確定オッズを指定し、第1段 `unified_opt_p24_stepe_catboost_blend_w098_w13` の `<RUN>/predictions.csv` を入力とする。

```bash
uv run python -m vanguard.analysis.build_meta_dataset \
  --predictions-path artifacts/backtest/unified_opt_p24_stepe_catboost_blend_w098_w13/<RUN>/predictions.csv \
  --config configs/backtest/unified_opt_p24_stepe_catboost_blend_w098_w13.toml \
  --output-path artifacts/meta_dataset/t67_fsd21_aligned_dm_tm_burden_split_odds_stepe_w098_w13.csv \
  --odds-snapshot t6 \
  --partial-predictions-odds-fallback \
  --confirmed-odds-source artifacts/confirmed_odds/full_confirmed_odds_t67_run_20260407_test_end_20260405.csv \
  --return-clip-max 20.0
```

#### 3) 週次主レーン実行（primary + shadow）

```bash
uv run task analysis:run-weekly-pipeline -- \
  --week-label "<YYYYwWW>" \
  --run-config-path "configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13.toml" \
  --shadow-config-path "configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_stepe_w098_w13.toml" \
  --count-for-cg1
```

#### 4) 複数週 shadow 監査

判定評価の標準は **2026w06〜w14**（`run-weekly-shadow-batch` の週範囲省略時既定）。詳細は `operations-guide.md` §3.6。

```bash
uv run task analysis:run-weekly-shadow-batch -- \
  --run-config-path "configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13.toml" \
  --shadow-config-path "configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_stepe_w098_w13.toml" \
  --confirmed-odds-source "artifacts/confirmed_odds/full_confirmed_odds_t67_run_20260407_test_end_20260405.csv" \
  --comparison-output-dir "artifacts/monitoring/mvp_weekly/shadow_comparison/runs/<実行ID>"
```

#### 5) 週次運用ヘルスチェック

```bash
uv run task analysis:check-weekly-operation-status -- --week-label "<YYYYwWW>"
```

#### 6) T-30 前提の全層再評価（`single_race_opt` を含む）

UI で**発走約 30 分前オッズ**（DB 上 `odds_anomaly.snapshots.t6`）を主に使う前提で、Stage1→メタ CSV→メタランナー→単体レース実験までを**頭から採り直す**手順の正本は `docs/spec/optimization-design.md` の **§6.4–6.5** とする。

### Phase D 整合の技術制約（要点）

- `profitability_runner.ev_thresholds` と `meta_model_runner.strategy.thresholds` は意味・尺度が異なるため単純コピー不可である
- Phase D の狭オッズ帯レーンは研究履歴として保持し、本番主判定は T67 主レーンで行う
- 単週判定はぶれが大きいため、運用判定では**複数週の比較**（多週 shadow・履歴レンジ）または**バックテスト上の感度・walk-forward**を重視する（新週未到達週に週次パイプラインだけを必須とはしない。`execution-backlog.md`「運用ポリシー」）

### 履歴証跡（参照先）

- `docs/analysis/evidence/archive/roadmap.md`
- `docs/analysis/evidence/archive/t67-operational-readiness.md`
- `docs/analysis/evidence/archive/phase-d-alignment.md`
- `docs/analysis/evidence/council-d1-d2-meta-lane-20260324.md`
