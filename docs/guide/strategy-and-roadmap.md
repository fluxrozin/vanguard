# 戦略とロードマップ（統合版）

## 目次

- [戦略方針](#戦略方針)
- [現在地（2026-06-01 更新）](#現在地2026-06-01-更新)
- [フェーズ計画](#フェーズ計画)
- [優先度バックログ（P0〜P4）](#優先度バックログp0p4)
- [採用ゲート](#採用ゲート)
- [成果物契約](#成果物契約)
- [運用準備チェック](#運用準備チェック)
- [フェーズ整合](#フェーズ整合)
- [次担当への最短導線](#次担当への最短導線)
- [補足履歴・再現コマンド](#補足履歴再現コマンド)

---

## 戦略方針

本書は中長期方針・判定基準・同期ルールの正本とする。直近作業キューは `docs/guide/execution-backlog.md` を正本とする。**Layer1（能力予測）と Decision（買い判断）の分離・タイムトラベル防止**のデータ契約は [`layer1-decision-layer-spec.md`](../spec/layer1-decision-layer-spec.md) を参照する（既定禁止リスト: `configs/layer1_pure/banned_feature_columns.json`）。

**開発主軸（優先リソース）**: 上記仕様に沿い、**Layer1 純粋レーンの拡張・禁止リストの保守・Decision の設計・実装**を先に進める。特徴量選択・メタ鎖・週次 P0 は運用品質のゲートとして継続する。**確定後オッズや市場代理を Layer1 学習行列に直接混ぜる変更**は、当該仕様の §3・§4 と `feature-selection-protocol.md` の合議・手順を先に満たすこと。**メタ入力に市場由来列を足す変更**は [`meta_market_column_boundary_20260423.md`](../analysis/evidence/meta_market_column_boundary_20260423.md) を満たすこと。

**Layer1 純粋・前走 ON のオフライン研究（P0 外・H1〜H25）**: [`a2_prev_research_hypotheses_and_h1_verify_20260424.md`](../analysis/evidence/a2_prev_research_hypotheses_and_h1_verify_20260424.md) を正本とする。正本 TOML の採否は [`a2_prev_scalars_layer1_pure_r1_20260423.md`](../analysis/evidence/a2_prev_scalars_layer1_pure_r1_20260423.md) **§8.5**。

### North Star

1. 再現可能性: 実行時点で利用可能な情報のみを使用すること
2. 収益性: `roi_proxy_corrected >= 1.00`
3. 生存性: `max_drawdown >= -0.20`（単券種）/ `>= -0.30`（複合・**8 券種へ枠連重みを載せた後も当面この帯で監視**し、帯の改定は [`p42_t2_6b_adoption_gate_numeric_closure_20260411.md`](../analysis/evidence/p42_t2_6b_adoption_gate_numeric_closure_20260411.md) の手順で合議する）
4. 安定性: seed・期間・券種差分で崩壊しないこと
5. 運用性: Web UI/CLI の双方で週次運用を再現可能であること

### 凍結項目

- 調教タイム系特徴量
- 実ブローカ発注 API

### Doctrine Integration 優先度（Plan §7.1 · 2026-06-01 同期）

**正本**: [`work/plan/doctrine-integration-plan.md`](../../work/plan/doctrine-integration-plan.md) · [`doctrine-integration-checklist.md`](../../work/plan/doctrine-integration-checklist.md) · 直近キュー [`execution-backlog.md`](execution-backlog.md)

| 優先 | Phase / トラック              | 状態（2026-06-01）                                                                               |
| ---- | ----------------------------- | ------------------------------------------------------------------------------------------------ |
| P0   | 層 A forward（Gate 1 正式）   | **P0 w22 完走**（2026-06-01）· W1=`2026w23` **DB 待ち**（`w1_ready=false`）                      |
| P0   | P17 Stage 5 観察              | **継続中** — Stage 4 リリース済（2026-05-27）· 新 PRO 統計 1 週・旧 API 410 ログはカレンダー待ち |
| P0   | P1 ⅛ Kelly · P7 auto-halt     | **本番反映済** · Gate 1 正式は層 A 2 週 PASS 後                                                  |
| P1   | 戦術 v2（`TacticProfile`）    | **実装完了**（2026-05-30）· Gate 2 条件付き GO staging · O5 観察中                               |
| P1   | マルチユーザー + 自動予測     | **Phase 0–5 実装済** · Phase 5 条件付き GO · 自動予測初回 success は開催日保留                   |
| P1   | OTP（オッズ時点パイプライン） | **C/D3 本番配線済** · **E Sprint 3 No-Go**（研究のみ）                                           |
| P2   | P5 Decision 本番 threshold>0  | **Phase 5.D 延期** · Shadow 層 B 完走済                                                          |
| P2   | Gate 2–4 正式                 | **下書き起票済** · forward 週到達後に合議                                                        |

**Rollback 凍結（合議 #6・#7）**: 調教タイム系（暗黙知 iii・iv）は Doctrine 期間中導入しない。A2 棄却項目（`roi_proxy_weight` linear/sqrt 等）は P5-1 完了まで再挑戦禁止（`feature-selection-protocol.md` §6.1）。

**中止条件（Plan §7.3）**: 3 Gate 連続不通過でロードマップ中止検討。P17 PLAY 統計混入は最重大ロールバック（`operations-guide.md` §5.8）。

## 現在地（2026-06-01 更新）

### サマリ（2026-06-01）

| 領域              | 状態                                                                                           | 正本                                                                                                                         |
| ----------------- | ---------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------- |
| **Web UI（P17）** | v3.0 Stable — `/pro`・`/play` 正本。旧 UI は `/legacy`。`single_race_opt` REST は **410 Gone** | [`webui-guide.md`](../spec/webui-guide.md)                                                                                   |
| **認証**          | Google OAuth（Auth.js）+ per-user 予算。CF Access **廃止済**（2026-05-29）                     | [`operations-guide.md`](operations-guide.md) §5.9                                                                            |
| **Doctrine 層 B** | P2/P3/P6/P8/P10/P12/P13/P14 等 **Merge GO 済** · P3 kl_filter **本番 ON**                      | [`doctrine-integration-checklist.md`](../../work/plan/doctrine-integration-checklist.md) §0.1                                |
| **Doctrine 層 A** | P0 **2026w22 完走** · Gate 1 正式 **保留** — `2026w23` DB 0 行（`w1_ready=false`）             | [`execution-backlog.md`](execution-backlog.md) · [`p0a_w22_prep_20260601.md`](../analysis/evidence/p0a_w22_prep_20260601.md) |
| **戦術 v2**       | `TacticProfile` 正本 · `VANGUARD_TACTIC_PROFILE_V2=1` 既定 ON · 分散カバー OFF                 | [`tactic-preset-redesign-design.md`](../../work/plan/tactic-preset-redesign-design.md)                                       |
| **OTP**           | C/D3 **本番配線済**（開発ホスト Meta τ 入り）· E **本番 No-Go**                                | [`odds-time-pipeline-design.md`](../spec/odds-time-pipeline-design.md)                                                       |
| **品質**          | 総合レビュー **PASS**（Major/Minor 0 · 2026-05-29 · 1062 tests）                               | [`comprehensive_review_repo_head_20260529.md`](../../work/review/comprehensive_review_repo_head_20260529.md)                 |

**日次オペ**: `uv run task analysis:probe-doctrine-forward-weeks` · `probe-p6-skip-races`（`forward_week_probe_latest.json` 正本）

**DB 待ちキュー**: Doctrine W1 `2026w23` · P17 Stage 5 本番旧 API ログ · 自動予測初回 `success`（いずれも**開催日/カレンダー**依存）。P0 `2026w22` は **2026-06-01 完走**済み

### 直近で確定した運用事実（2026-05-27 〜 2026-06-01）

1. **P17 Stage 4 リリース**（2026-05-27）— `(operator)/` 昇格 · legacy 隔離 · 旧 API 410 · 旧統計 `artifacts/legacy_single_race/20260527/`
2. **P13 ダッシュボード統合**（2026-05-28）— `V2DoctrineAlignmentPanel` を `/pro` / Dev `/dev/pro` へ統合（専用 `/pro/doctrine` 廃止）
3. **性能ダッシュボード**（2026-05-28）— Perf-1〜4 実装 · Dev 正本 `/dev/pro`
4. **マルチユーザー本番切替**（2026-05-29）— Phase 5 条件付き GO · per-user 予測 `var/predictions/{user_id}/`
5. **戦術 v2 完了**（2026-05-30）— Gate 2 条件付き GO staging · OOF 証跡
6. **OTP D3 運用締め**（2026-06-01）— Meta live τ 入り · 週次 t6 と本番 τ の二系統並走を文書化
7. **OTP E Sprint 3**（2026-06-01）— 軌道特徴 R&D 完了 · **本番 Stage1/Meta 配線見送り**

### 残タスク（戦略レベル · 2026-06-01）

1. **層 A forward** — W1=`2026w23` 到達後 `run_doctrine_layer_a_weekly.sh` · Gate 1 正式合議
2. **P17 Stage 5 完了** — 新 PRO 統計 1 週 · PLAY 混入ゼロ · 旧 API アクセスゼロ（運用ログ）
3. **自動予測** — 初回 `success` / t6 retry（開催日）
4. **Gate 2–4 正式** — forward 週 PASS 後 · 下書きは [`doctrine_integration_gate*_formal_draft_20260528.md`](../analysis/evidence/)
5. **Layer1 / Decision 主軸** — 本番 `decision_score_threshold > 0` は **入れない**（Shadow 継続）

### 履歴サマリ（2026-04-28 以前 · 詳細は下記節）

- T2-8v2 / L2c 200 円維持 · M1–M5 マイルストーン完了 · 確定オッズ strict 再整合 · 枠連本番採用 — いずれも **現行本番設定の前提**として有効
- `single_race_opt` — **P17 Stage 4 で REST/UI 廃止済**。legacy `/legacy/race/*` のみ参照用。監査ログ標準化（P2-6）は完了済

---

## 現在地（2026-04-28 更新 · 履歴参照）

- **T2-8v2 / ポートフォリオ MILP（三連単・L2c）**（**2026-04-28**〜**29**）: 本番 `best_portfolio_config.toml` で**生** `w_trifecta=0.02` ・`w_quinella` 減算（主軸4:非主軸4 = **0.7:0.3** 維持）により券種別 `type_cap` を 100 円台化し、P44 正本 `p44_t2_8v2_l1l2_aligned_20260426_budget5k` を再実走。L2a 数値正本（[`p42`](../analysis/evidence/p42_t2_8_v2_primary_bet_type_selection_l1_l2_20260426.md) §5.1.2 ）と CI 凍結 `tests/fixtures/t2_8_l2a/*.csv.gz` ・`task t2-8-l2a-gate-check-ci` を**同期**（診断: §9.4.2 歴史、正本: **(7)** ）。**L2c 円**（`show`/`wide` **各 200**・hard）は **2026-04-29** に**維持で合議確定**（[`p42`](../analysis/evidence/p42_t2_8_v2_primary_bet_type_selection_l1_l2_20260426.md) §7.1a ・`future-work-track` §4.4.4 項7 ）。**次の定期作業**は L2a の四週目安再評価（`execution-backlog.md` T2-8v2）の枠での L2c 再検討（**任意**）
- Stage1 は推論バンドル化と整合テストを完了している
- 第2段メタは rollback 判定 2 段階化後、`shrink` を含む継続監視フェーズである
- M3（連系拡張・**API は 8 券種**に `frame_quinella` を含む。**2026-04-11** 本番 `best_portfolio_config.toml` に **`w_frame_quinella > 0`** を反映）は Phase 1〜3 と a4-compare を完了し、本番設定へ反映済みである
- M1 は hard gate を撤回し、soft monitor 運用へ移行済みである（**M1〜M3・M5 のマイルストーン完了**は [`m1_m5_product_ops_milestone_closure_20260411.md`](../analysis/evidence/m1_m5_product_ops_milestone_closure_20260411.md) を参照）
- バックテスト・週次入力のカレンダー端を **2026-03-29** まで延長し、**DB `data_division='7'` 由来の確定オッズ**を strict（`confirmed_missing=0`）で再エクスポートしたうえで、Stage1・メタデータセット・メタ再学習（primary / stepe）を再整合した
- 多週 shadow 監査の **CLI 省略時既定**を **2026w06〜w14**（9 週）とし、同レンジでの比較レポート上は **候補(維持可)** 等の判定を確認した（単週のみの劣化は `build_shadow_weekly_comparison_report` の閾値解釈に従う。先頭週は `predictions_meta.csv` の日付端に依存し、`operations-guide.md` §3.6 を参照）

### 直近で確定した運用事実

1. 週次実行は `period.test_end` と `week_label` の整合を **R1 前**に検証する運用とする（手順正本: [`operations-guide.md`](operations-guide.md) §3.1.1 · 障害: 同 §7.1）
2. `2026w13` 再実行で `latest_rollback_status=warn`、`recommended_action=shrink` を確認した
3. `w01-w12` 再評価で `stop` 連鎖が解消した
4. ~~`single_race_opt` は監査ログ標準化と段階導入準備を完了した~~ — **P17 Stage 4（2026-05-27）で REST 410・UI 廃止済**。P2-6 監査ログ標準化は完了。legacy `/legacy/race/*` のみ参照用（**P2-7 Step5** は週次・任意頻度の運用証跡 · `execution-backlog.md` **P2-7.1**）
5. 確定オッズは `scripts/export_confirmed_odds_for_predictions.py`（`analysis:export-confirmed-odds-for-predictions`）で predictions キー全体をカバーし、`--strict` で欠損ゼロを検証する
6. **2026w12 / w13** の週単体では戦略上の BET はあるが **的中がなく `roi_confirmed = 0`** となり、補正係数のポイント推定が **NaN** になる（実装上妥当。詳細は `operations-guide.md` §3.7）
7. 単体レース実験の **期待対実現・連系決済**は `optimization-design.md` §6.3、`analysis:export-settlement-payouts-supplement`、および `analysis:single-race-opt-experiments` の `--with-settlement` / `--settlement-payouts-csv` に集約した
8. **新週待機中 (P0-B)** の手順・rollback 表・任意方針は `execution-backlog.md` の P0-B 節に集約した（`status_snapshots/` の README 参照）
9. **枠連の本番ポートフォリオ採用（2026-04-11）**: `artifacts/portfolio_opt/best_portfolio_config.toml` に **`w_frame_quinella > 0`** 等を反映。契約・進捗の英覧は `docs/spec/api-and-data-contract.md` **§5.3**、タスク正本は `docs/spec/future-work-track.md` **§4**。**API** は `_portfolio_params_cache` のため **設定変更後は再起動**が必要な場合がある（`feature-selection-protocol.md` §3.4 E）
10. **新週到達軽確認（2026-04-16）**: DB `load_race_entries` にて **ISO 週 2026w16（2026-04-13〜19）は 0 行**（未到達）。主レーン用 c02 メタ CSV の **`race_date` 最大は 2026-04-12**。**2026w16 の P0-A** はデータ到達後に `execution-backlog.md` P0-B.1 の鎖を実施する（証跡: [`p26_week_arrival_probe_20260416.md`](../analysis/evidence/p26_week_arrival_probe_20260416.md)）

### 残タスク（優先度順の目安）

直近キューの正本は `docs/guide/execution-backlog.md` とする。ここでは戦略レベルの抜けのみ列挙する。

1. **新週到達後**: **P0 テンプレ**は `execution-backlog.md` P0-B.1（当週パラメータ）· **手順正本**は [`operations-guide.md`](operations-guide.md) §3.1.1。DB・メタ CSV に対象週が現れたあと、**4 TOML `test_end` 延長** → 全鎖 → `recommended_action` / `rollback_reason` の確認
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

- **主力券種選定の判定順**（P4-2 運用拡張・T2-8）:
  1. **L1（執行非依存）**: 候補母集団（`ev_adj` 等）で券種の相対比較を行う
  2. **L2（執行依存）**: **母数/執行ゲート** — `n_bets` が下限以上で、継続的に約定していること
  3. **L2 収益ゲート**: `roi_on_stake >= 1.00` かつ `roi_slippage_3pct >= 1.00`
  4. **L2 安定ゲート**: `early/late` 分割で符号反転や片側崩壊がないこと
  5. 上記通過後に `hit_rate` を補助指標として順位付けすること
- **二層運用（v2.1）**: TOML 生`w` における **主軸4券**（`exacta` / `show` / `trio` / `wide`）の和と **非主軸4券** の和の比を **0.7 : 0.3** とする（2026-04-26 合議。正規化後の厳密一致は `future-work-track.md` §4.4.3 を参照）。歴史的な「0.80〜0.90 / 0.10〜0.20」表現は v1 比較用である
- **推奨可決（2026-04-28）**: 上記方針は `p42` **§5** 冒頭の**横断突合**（`future-work-track` §4.4 ・本書・`execution-backlog` T2-8v2）で**食い違いなし**と確認され、**推奨案として可決**済みである
- **正本参照**: 運用プロトコルは `future-work-track.md` §4.4、手順・L1/L2 は `p42_t2_8_v2_primary_bet_type_selection_l1_l2_20260426.md`、**数値・L2a ゲートは同 p42 §5.1.2**、v1 実測は `p42_t2_8_primary_bet_type_selection_20260426.md`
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

### single_race_opt（**2026-05-27 以降は廃止 · 履歴参照**）

**現行**: PRO 戦術は `pro_race_tactic` + `TacticProfile`（[`webui-guide.md`](../spec/webui-guide.md) §9.4.5）。`GET/PUT .../single-race-*` は **410 Gone**。

以下は legacy 運用期の監査手順として残す。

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

1. [`execution-backlog.md`](execution-backlog.md) 冒頭 **「今週の優先タスク」** — OTP / Doctrine DB 待ち / マルチユーザー残タスクを確認
2. `forward_week_probe_latest.json` — `p0_ready` / `w1_ready` が true か（日次 `probe-doctrine-forward-weeks`）
3. 本書 **「現在地（2026-06-01）」** — 層 A / P17 Stage 5 / 自動予測の待ち状態を把握
4. **新週 P0-A**: [`operations-guide.md`](operations-guide.md) **§3.1.1**（全鎖・4 TOML `test_end`）→ 当週パラメータは `execution-backlog.md` **P0-B.1**
5. 実行後は `artifacts/monitoring/mvp_weekly/` と checklist / `execution-backlog.md` を更新

**Layer1 主軸（研究）**: 新週 P0 到達後に P0-A。A2 前走 ON は **2026-04-29 打ち切り**（再開は合議のみ）。L2c 200 円は **2026-04-29 維持確定**（[`p42`](../analysis/evidence/p42_t2_8_v2_primary_bet_type_selection_l1_l2_20260426.md) §7.1a）

### 正本同期ルール

以下を変更した場合は、関連文書を同時更新すること。

1. 券種範囲
2. 評価指標
3. 停止条件
4. フェーズ判定
5. **新週 P0-A 完走**（4 TOML `[period].test_end` · strict 確定オッズ · `mvp_weekly/<week>.json` · 必要なら `results-history` §6）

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

## 補足履歴・再現コマンド

時系列経緯（T67 主レーン採用〜H1-H18 研究索引〜枠連ポートフォリオ）、T67 運用判断（固定事項）、再現コマンド（Stage1〜メタ〜週次〜shadow〜ヘルスチェック）、Phase D 整合制約、履歴証跡リンクは [`archived-logs.md`](../history/archived-logs.md)「補足履歴（strategy-and-roadmap より移動）」に移動した。

再現コマンド（Stage1〜メタ〜週次〜shadow〜ヘルスチェック）の正本は [`execution-backlog.md`](execution-backlog.md) **「実行コマンド」「詳細実験コマンド索引」** および [`archived-logs.md`](../history/archived-logs.md) を参照する。
