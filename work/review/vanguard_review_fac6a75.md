# Vanguard 総合コードレビュー報告書

**対象 git ref:** `fac6a75`
**レビュー実施:** 2026-06-04
**レビュー範囲:** 5 フェーズ（§1〜§5）/ 対象ファイル数: 1,113 ファイル中 約 60 ファイルを精読

---

## 重大度定義

| 記号 | 定義 |
|------|------|
| 🔴 **Blocker** | I1〜I7 違反・データリーク・マージ・本番反映不可 |
| 🟠 **Major** | バグ・セキュリティ・本番リスク → 修正必須 |
| 🟡 **Minor** | 仕様追随遅れ・テスト不足 → 次スプリントで解消可 |
| ⚪ **Nit** | typo・スタイル → 機能影響なし |
| ✅ | 問題なし（根拠を確認済み） |

---

## 総括サマリー

| フェーズ | Blocker | Major | Minor | Nit |
|----------|---------|-------|-------|-----|
| §1 全体コードレビュー | 0 | 5 | 8 | 4 |
| §2 予測パイプライン | 0 | 2 | 3 | 0 |
| §3 馬券戦略 | 0 | 4 | 7 | 1 |
| §4 データリーク | 0 | 2 | 3 | 0 |
| §5 API・セキュリティ | 1 | 5 | 8 | 2 |
| **合計（重複排除後）** | **1** | **13** | **21** | **6** |

**現行本番パス（`layer1_pure_wf_l1_1_i2_20260602.toml`・`ensemble=false`・`ensemble_oof_stacking=false`）における I1〜I7 直接違反は検出されなかった。**  
全 Blocker/Major の大多数はオプション機能（`ensemble_oof_stacking=True`・auth bypass）を有効化した場合に顕在化する条件付き問題か、UI 表示上のロジック誤り（dd_headroom）である。

---

## §4 データリーク（§4: Data Leak）

### ✅ 確認済み問題なし（現行本番パス）

| 確認項目 | 根拠 |
|----------|------|
| I1 純粋レーン（`layer1_pure=True`） | `model.py` で `assert_layer1_training_columns_pure()` が必須実行される |
| Walk-forward 時系列分割 | `df.sort_values("race_date")` → `train_dates = unique_dates[:test_start_idx]`（シャッフルなし）|
| Target Encoding のリーク | `compute_target_encoding(fit_raw, test_df)` — fold の train 統計のみ使用 |
| Calibration split | `_split_train_calib()` が時系列末尾で分割（ランダムなし）|
| 前走 SQL の時系列不等号 | `vhp.race_date < target.race_date`（厳密な `<`）|
| 種牡馬 PiT の merge_asof | `allow_exact_matches=False, direction="backward"` でレース月前月以前のみ使用 |
| OOF 契約（oof_odds_contract.py）| `validate_t6_oof_contract` が `legacy_odds` 列残存を raise で検出、t6 vs settlement_odds の分離が正しく実装 |

---

### 🟠 Major

#### M-D1: `build_training_dataset.py` — 確定オッズが T-30 プロキシとして meta 特徴量に混入（時系列リーク）

**ファイル:** `src/vanguard/analysis/build_training_dataset.py`

**問題:**

```python
validated["odds_t30"] = validated["odds_t30_actual"].fillna(validated["odds_proxy_confirmed"])
```

`odds_proxy_confirmed` の源泉は `race_entries.odds`（JV-Data 区分 '7' = 月曜確定情報）。T-30 スナップショットが存在しない行（`is_t30_proxy=True`）において、レース締め切り後に確定したオッズが `odds_t30` として代入される。

結果として `implied_prob = 1.0 / odds_t30`、`odds_rank_t30`、`base_ev` が確定後の市場情報を含む。古い歴史データ（T-30 整備前の期間）では proxy 率が高く、meta-model の `confidence_gap` が実際より信頼性の高い値に対して計算されるため、I2 採用ゲートの `roi_proxy_corrected` が過大評価される。

**修正案:**

```python
# Option A: proxy 行を学習から除外
if cfg.run.exclude_t30_proxy_rows:
    feature_v0 = feature_v0[~feature_v0["is_t30_proxy"].fillna(False)]
```

---

#### M-D2: `build_meta_dataset.py` — `--partial-predictions-odds-fallback` 時に確定オッズが meta 特徴量に混入

**ファイル:** `src/vanguard/analysis/build_meta_dataset.py`

**問題:**

```python
merged.loc[missing_mask, "odds_t30"] = pd.to_numeric(
    merged.loc[missing_mask, "odds"], errors="coerce"
)
```

`predictions.odds` は `profitability_runner.py` 経由で `race_entries.odds`（区分 '7' 確定オッズ）由来。`partial_fallback_rows` 件で M-D1 と同等の確定オッズリークが発生する。

**修正案:** `odds_t30_source == "predictions_odds"` 行を meta-model 訓練スクリプト側で除外する処理を追加する。`BuildSummary.partial_fallback_rows` を閾値アラートに組み込む。

---

### 🟡 Minor

#### m-D1: `LAYER1_PURE_CODE_EXCLUDED_FEATURES`（9 列）と `banned_feature_columns.json` exact（15 列）の乖離

**ファイル:** `src/vanguard/analysis/features.py`, `configs/layer1_pure/banned_feature_columns.json`

JSON に含まれるがコード定数に含まれない 6 列: `rank_ratio`、`signed_kl`、`kl_zone_multiplier`、`implied_prob_normalized`、`odds_flow_signed`、`body_weight_today_z`

これらは Portfolio/Decision 層でのみ生成され `get_feature_columns()` の戻り値には現れない。実害はないが、`LAYER1_PURE_CODE_EXCLUDED_FEATURES` の docstring に「このセットはコードフィルタ用。JSON はより広い集合をカバーする」と明記し意図的な差分として記録する。

---

#### m-D2: `is_t30_proxy` フラグの下流フィルタリング機構がない

**ファイル:** `src/vanguard/analysis/build_training_dataset.py`

`is_t30_proxy` フラグは `dataset_meta.json` に件数として記録されるが、`feature_v0.parquet` / `train_long.parquet` に列として含まれない。下流の meta-model 学習パイプラインから proxy 行を除外できない。

**修正案:** `_CONTRACT_COLUMNS` に `is_t30_proxy` を追加し、下流で選択的除外を可能にする。

---

#### m-D3: `features.py` の `market_consensus`・`odds_deviation` が `build_features()` で常に生成される

**ファイル:** `src/vanguard/analysis/features.py`

`_bf_stage_burden_cross_synthetic_sire()` が `market_consensus`・`odds_deviation` を無条件生成する。`layer1_pure=True` 時はホワイトリストから外れているため直接の問題はないが、`_bf_stage_flags_targets_validate()` が `layer1_pure` 引数なしで `get_feature_columns()` を呼ぶため、validation ログと実際の学習特徴量が乖離する。

**要確認:** ETL の `race_entry_stats` テーブルの INSERT/UPDATE タイミングが「成績確定（区分 '7'）後の更新を行わない」ことを jvstable 側のコードで確認すること（`jockey_year_win_rate` の時系列健全性）。

---

## §2 予測パイプライン（Prediction Pipeline）

### ✅ 確認済み問題なし

| 確認項目 | 根拠 |
|----------|------|
| `_fit_calibrator` の train/val 分離 | `calib_df`（時系列末尾分割）でのみ fit し、test データで apply |
| `_apply_calibration` の適用順序 | fit on calib → predict on test の正しい順序 |
| Isotonic Regression 出力範囲 | `y_min=0.001, y_max=0.999, out_of_bounds="clip"` |
| Platt scaling 出力範囲 | `predict_proba` により自然に `[0, 1]` |
| inner fold の Target Encoding | `compute_target_encoding(inner_train_raw, inner_val_raw)` の正しい形式 |

---

### 🟠 Major

#### M-P1: inner OOF スプリットに時系列リーク（`_fit_ensemble_oof_stack_logistic` / `_fit_diverse_oof_stack_logistic`）

**ファイル:** `src/vanguard/analysis/model.py:447, 1328`

**問題:**

```python
chunks = np.array_split(np.array(u_dates, dtype=object), n_sp)
for k, val_dates_arr in enumerate(chunks):
    val_dates = set(val_dates_arr.tolist())
    tr_mask = ~raw_fit_aligned["race_date"].isin(val_dates)  # 未来日付を含む
```

`np.array_split` による等分 k-fold 分割であり walk-forward ではない。chunk k の検証データより後の日付（chunk k+1, k+2, ...）が `inner_train_raw` に含まれる。デフォルト `inner_splits=3` で 2/3 の fold、`inner_splits=5` で 4/5 の fold が未来データを参照する。

この問題は OOF スタッキングに使われる meta-learner の係数計算に影響する。base モデル自体は outer fold の `fit_df`（時系列順）から学習されるため直接の Blocker ではないが、meta-learner の blend 重みが時系列バイアスを持つ。

**現行本番への影響:** 本番設定（`ensemble=false`、`ensemble_oof_stacking=false`）では発動しない。

**修正案:**

```python
# walk-forward inner split
for k in range(1, n_sp + 1):
    train_dates = set().union(*[set(chunks[i].tolist()) for i in range(k - 1)])
    val_dates = set(chunks[k - 1].tolist()) if k <= len(chunks) else set()
    tr_mask = raw_fit_aligned["race_date"].isin(train_dates)
```

---

#### M-P2: `ensemble_oof_stacking=True` 時のバックテスト/推論不一致とキャリブレーション域外適用

**ファイル:** `src/vanguard/analysis/model.py:2764–2767`, `src/vanguard/services/inference_engine.py`

**問題:**

```python
if stack_meta is None:
    last_tree_ensemble_blend = TreeEnsembleBlendConfig(w_lgb, w_cat, w_xgb)
else:
    last_tree_ensemble_blend = None   # ← ブレンド設定を破棄
```

`stack_meta is not None`（OOF スタック成功）のとき:

1. `stage1_tree_ensemble.json` が保存されない → 推論エンジンは LGBM 単独で動作
2. 保存済みキャリブレーターは `stack_meta.predict_proba([lgbm, cb])[:, 1]`（ブレンド確率）上で fit
3. 推論時は `lgbm.predict_proba(x)[:, 1]` の分布でそのキャリブレーターを適用

バックテスト評価は LGBM+CatBoost meta blend で行われるが、本番推論は LGBM 単独になる。さらにキャリブレーターがブレンド分布でフィットされているため、LGBM 単独出力に適用すると系統的な確率誤差が生じる。

**現行本番への影響:** 本番設定（`ensemble=false`）では発動しない。`diverse_ensemble` 系設定でも同様の不整合が存在する。

**修正案（Option A）:**

```python
# stack_meta を stage1_stack_meta.joblib として保存
if artifacts.stack_meta is not None:
    joblib.dump(artifacts.stack_meta, output_dir / "stage1_stack_meta.joblib")
# inference_engine.py でブレンド後に stack_meta を通す
x_stack = np.column_stack([lgbm_pred, cb_pred])
raw_proba = engine.stack_meta.predict_proba(x_stack)[:, 1]
```

---

### 🟡 Minor

#### m-P1: ツリーブレンド重みの正規化バリデーション不在

**ファイル:** `src/vanguard/services/inference_engine.py`

`stage1_tree_ensemble.json` から `w_lgb + w_cat + w_xgb` の合計が 1.0 であることのバリデーションがない。

```python
# 修正案: ロード後に追加
total = wl + wc + wx
if abs(total - 1.0) > 1e-4:
    logger.error("ツリーブレンド重みの合計が 1.0 ではない", w_lgb=wl, w_cat=wc, w_xgb=wx, total=total)
    blend_ok = False
```

---

#### m-P2: model.py のモデルアーティファクトロードに例外ハンドリングなし

**ファイル:** `src/vanguard/services/inference_engine.py:_load_engine()`

`joblib.load(model_path)` が壊れたファイルを読む場合、例外がそのまま伝播する。

```python
try:
    lgbm_model = joblib.load(model_path)
except Exception:
    logger.error("stage1 モデルのロードに失敗", path=str(model_path), exc_info=True)
    return None
```

---

#### m-P3: Kelly バンクロールが静的で実現損益を反映しない

**ファイル:** `configs/portfolio/budget_profile_5000_180000.toml`, `src/vanguard/analysis/portfolio_simulator.py:1248`

`kelly_bankroll = 857000` は固定値。バンクロールが減少しても同基準でベット額を計算するため、実際の資産比率から見て過剰ベットになりうる。1/8 Kelly（`kelly_fraction=0.125`）と `kelly_max_bet_per_ticket=5,000` のハードキャップで実質的に緩和されているが（最大 0.58%/bet）、理論上の正確性を欠く。

```python
# 修正案: 週次運用時に更新
def update_kelly_bankroll(params: PortfolioParams, realized_pnl_week: int) -> PortfolioParams:
    new_bankroll = max(params.kelly_bankroll + realized_pnl_week, params.kelly_bankroll * 0.5)
    return params.model_copy(update={"kelly_bankroll": new_bankroll})
```

---

## §3 馬券戦略（Betting Strategy）

### ✅ 確認済み問題なし

| 確認項目 | 根拠 |
|----------|------|
| Kelly 式の数値的正確性 | `f_star = (p_hit*b - (1-p_hit)) / b = (p_hit*odds_adj - 1) / (odds_adj - 1)` は標準 Kelly と一致 |
| I3 遵守（staking_mode 直接変更なし）| `build_auto_halt_precheck_audit` は `monitoring_only=True`。変更関数はレガシーとマーク済み |
| PLAY データの PRO 集計除外 | `exclude_play_from_mvp_weekly_bet_rows()` を明示呼び出し |
| per_ticket_cap と kelly_max 優先順位 | `min(recommended_bet_unit, effective_cap, kelly_max)` の順序は正しい |
| 100 円切り捨てタイミング | スケーリング後に `_round_down_bet_unit` を適用（二重丸めなし）|
| hard → soft → greedy の fallback | `milp_on_hard_infeasible_try_soft` フラグが正しく機能 |
| 全 4 トリガーの実装 | `consecutive_losses≥20` / `rolling_roi<0.85` / `drawdown<-0.25` / `weekly_roi<0.7` と仕様一致 |
| 全 8 券種の的中判定 | 単勝・複勝・ワイド・馬連・馬単・3連複・3連単・枠連すべて正しく実装 |
| 出走取消・馬返還の処理 | `settlement_refund.py` が race_cancelled / horse_scratched を stake 返還・profit=0 として処理 |
| 払い戻し計算（100 円単位）| `return_jpy = (stake_jpy * payout_per_100) // 100`（JRA 確定払戻額から正しく計算）|

---

### 🟠 Major

#### M-S1: EV 定義が `ev_strategy.py` と `portfolio_simulator.py` で非整合

**ファイル:** `src/vanguard/analysis/ev_strategy.py`, `src/vanguard/analysis/portfolio_simulator.py`

`ev_strategy.py` は `alpha_strict=0.85` を全券種共通で使用:

```python
ev_085 = pred_proba * (capped_odds * 0.85) - 1
```

`portfolio_simulator.py` は券種別スリッページ率で `odds_adj` を計算:

```python
odds_adj = odds_raw * (1.0 - odds_slippage_rate)  # win:3%, trifecta:8%
ev_adj = p_hit * odds_adj - 1.0
```

| 券種 | ev_strategy alpha | portfolio_simulator effective alpha |
|------|-------------------|--------------------------------------|
| 単勝 | 0.85 | 0.97（slippage 3%）|
| 3 連単 | 0.85 | 0.92（slippage 8%）|

**修正案:** モジュール先頭に「本 alpha は分析用バッファ。`portfolio_simulator` の `ev_adj` とは別定義」とコメント追記するか、券種別 alpha マップを導入する:

```python
_BET_TYPE_ALPHA: dict[str, float] = {
    "win": 0.97, "show": 0.97, "wide": 0.97,
    "quinella": 0.97, "exacta": 0.97, "frame_quinella": 0.97,
    "trio": 0.95, "trifecta": 0.92,
}
```

---

#### M-S2: MILP 目的関数がリスク中立（設計上の制約として記録）

**ファイル:** `src/vanguard/analysis/milp_selector.py:164`

```python
obj = pulp.lpSum(y[i] * ev_vals[i] for i in idx)
```

`y[i]` は 100 円単位の整数変数、`ev_vals[i] = ev_adj` なので、目的関数は `maximize Σ bet_amount_i × EV_i`（期待利益最大化）。これは **リスク中立** であり Kelly 最大化（期待対数資産成長）とは異なる。`kelly_max_bet_per_ticket=5,000` のハードキャップが実質的なリスク制御を担っており、本番設定では最大ベット 0.58%/bankroll のため緩和されているが、設計意図の文書化が必要。

**また API 版との不整合がある:**

```python
# API 版: x[i] は 0/1 二値 → 賭け金を考慮しない
obj = pulp.lpSum(x[i] * (candidates[i].expected_return_index - 1.0) for i in idx)
```

DataFrame 版は `EV × 賭け金` を最大化するが、API 版は `EV × チケット数` を最大化する。同じ候補セットでも異なる選択結果になりうる。

**修正案:** API 版も `x[i] * recommended_bet_unit * (eri[i]-1.0)` に揃えて「期待利益最大化」に統一するか、設計意図を文書化する。

---

#### M-S3: MILP 目的関数の LP 変数上限制約が不完全

**ファイル:** `src/vanguard/analysis/milp_selector.py:195`

```python
prob += y[i] >= x[i]
prob += y[i] * 100 <= params.max_bet_per_race * x[i]
```

上限が `max_bet_per_race`（全体上限）であり、券種別 `type_cap` が使われていない。`type_cap` 制約は `lpSum(y[i]*100 for i in bt_indices) <= type_cap` で合計に掛かっているが、個別チケットへの上限は全体予算になっている。

**修正案:**

```python
prob += y[i] * 100 <= type_cap_for_ticket * x[i]  # type_cap を per-ticket にも適用
```

---

#### M-S4: 破産確率（Ruin Probability）の定量的な制御ロジックがない

**ファイル:** 全戦略レイヤー

フォーマルな破産確率計算が存在しない。現行の保護機構は:

- 1/8 Kelly + `kelly_max_bet_per_ticket=5,000` yen（最大 0.58%/bankroll）
- `auto_halt`: `rolling_roi<0.85` / `drawdown<-0.25`

これらは実用的な保護として機能するが、理論的な破産確率の定量化（例: Gambler's Ruin 公式、モンテカルロ）がなく、特定シナリオ下での最悪ケースが不明。

**推奨:** 週次レポートに月次破産確率推定値（モンテカルロ 10,000 試行）を追加する。

---

### 🟡 Minor

#### m-S1: `ev_strategy.py` の `odds_cap=50.0` が 3 連単分析に不適切

**ファイル:** `src/vanguard/analysis/ev_strategy.py`, `src/vanguard/config.py:111`

`odds_cap: float = 50.0` により、3 連単オッズが 2,000 倍でも 50 倍として EV を計算する。`portfolio_simulator.py` の `max_odds_trifecta=2,000` と乖離が大きい。

**修正案:** 分析用 odds_cap を券種別に設定するか、`cap=None`（無制限）オプションを追加する。

---

#### m-S2: equity_curve がベット額正規化で絶対損益を反映しない

**ファイル:** `src/vanguard/analysis/auto_halt.py:164`

```python
cumulative += profit / max(bet_amount, 1.0)
equity_curve.append(cumulative)
```

各点が `profit / bet_amount`（ベット額正規化）の累積。100 円ベット損失と 5,000 円ベット損失が同等の equity_point として記録され、実際のバンクロールへの影響を反映しない。

**修正案:** `cumulative += profit / reference_bankroll` で絶対金額ベースに変更する。

---

#### m-S3: auto_halt の halt 解除条件がコード上に不在

**ファイル:** `src/vanguard/analysis/auto_halt.py`

`should_halt=True` を返す関数はあるが、halt を解除する関数が存在しない。「manual_review 完了」後の解除フローが運用手順書のみに依存している。

```python
@dataclass(frozen=True)
class AutoHaltReleaseRecord:
    released_at: str
    released_by: str
    triggered_names: tuple[str, ...]
    review_note: str

def validate_halt_release(record: AutoHaltReleaseRecord) -> bool:
    """I7: Shadow + 採用ゲート + 合議の完了確認."""
    return bool(record.released_by) and bool(record.review_note)
```

---

#### m-S4: `_scale_down_to_budget` の収束安全性

**ファイル:** `src/vanguard/analysis/tactic_stake_policy.py`

ループの break 条件は存在するが、`b_disp=50`（100 円未満）のような境界値で `_round_down_bet_unit` が 100 を返し続け余分な反復が発生する。実害は少ないが明示的な最大反復回数を設定することを推奨:

```python
max_rounds = max(b_disp // _BET_UNIT_JPY + 1, 1)
for _round in range(max_rounds):
    ...
```

---

#### m-S5: `rolling_roi` の per-bet ROI が `max(0.0, ...)` で切り捨て

**ファイル:** `src/vanguard/analysis/auto_halt.py:163`

```python
bet_rois.append(max(0.0, (bet_amount + profit) / bet_amount))
```

不的中時の ROI が常に `0.0` になる。rolling 平均が楽観的になる可能性があるが、「賭け金以上は失わない」という事実に基づく仕様であれば docstring に明記が必要。

---

#### m-S6: 代替アプローチとの比較（設計記録）

| 手法 | 現行との比較 | 推奨 |
|------|-------------|------|
| Full Kelly | 理論的最適成長だが pred_proba 誤差で破産リスク大 | **不採用が正しい**（1/8 Kelly が合理的）|
| 固定 1% フラット | 実装簡単だが EV 大小を資金配分に反映不可 | 劣る |
| MILP → Kelly 目的関数 | 非線形 MINLP になり PuLP+CBC では解けない | 現行の 2 段階近似（MILP 選択 + Kelly サイジング）を維持 |
| LambdaMART 本格活用 | 実装済み（`_build_lgbm_ranker`）だが本番無効 | ablation 結果次第で有効化を検討 |
| Conformal Prediction | 「予測信頼度不足の賭けをスキップ」できる | 中長期的な追加として検討価値あり |

---

## §1 全体コードレビュー（Overall Code Review）

### ✅ 問題なし

| ファイル | 根拠 |
|----------|------|
| `analysis/layer1_pure_guard.py` | I1 ガードの実装は正確。assert は `model.py` から `layer1_pure=True` 時に必須実行 |
| `services/tactic_profile.py` | `_FORBIDDEN_DELTA_PORTFOLIO_FIELDS` に `staking_mode`・`decision_score_threshold`・`kelly_fraction` を含む。Delta が変更不可 |
| `api/routes/portfolio.py` | 全エンドポイントに `Depends(get_current_user)`。preview→commit 2 段階フロー正常 |

---

### 🟠 Major

#### M-C1: `portfolio_mutation_service.py` — `dd_headroom` 計算式が逆転

**ファイル:** `src/vanguard/services/portfolio_mutation_service.py:261`

```python
# 現在（誤り）
dd_headroom = (dd_min - current_dd) * 100_000 - max_bet_delta_jpy
```

`dd_min=-0.20`、`current_dd=-0.15`（現状が良好）のとき `(-0.20 - (-0.15)) * 100_000 = -5,000` → **常に負になり「余裕がない」と誤表示する。**

```python
# 修正案（正しい）
dd_headroom = (current_dd - dd_min) * 100_000 - max_bet_delta_jpy
# = (-0.15 - (-0.20)) * 100_000 - delta = 5,000 - delta  ← 正の余裕
```

---

#### M-C2: `portfolio_mutation_service.py` — 採用ゲートエラーのサイレント抑制

**ファイル:** `src/vanguard/services/portfolio_mutation_service.py:253–257`

```python
except (OSError, json.JSONDecodeError, TypeError, ValueError):
    pass  # ログなし
```

採用ゲート評価が失敗しても画面上は正常に見える。

**修正案:**

```python
except (OSError, json.JSONDecodeError, TypeError, ValueError) as exc:
    logger.warning("adoption_gate_load_failed", error=str(exc))
```

---

#### M-C3: `api/routes/predictions.py` — `refresh_race` に認証なし

**ファイル:** `src/vanguard/api/routes/predictions.py:89–99`

`Depends(get_current_user)` が引数にない。認証なしで任意の `race_id` に対して DB 再同期をトリガーできる（前回・§5 と共通）。

**修正案:** `user: Annotated[UserContext, Depends(get_current_user)]` を追加する。

---

#### M-C4: `api/routes/predictions.py` — `fetch_job_status` に認証なし

**ファイル:** `src/vanguard/api/routes/predictions.py:137–150`

`job_id` が推測可能または漏洩した場合、他ユーザーのジョブ状態が露出する（§5 と共通）。

**修正案:** `user: Annotated[UserContext, Depends(get_current_user)]` を追加し、ジョブが当該ユーザーのものか確認する。

---

#### M-C5: `middleware/auth.py` — DB 障害と「ユーザー不在」が同一エラーコードで返される

**ファイル:** `src/vanguard/middleware/auth.py:75–77`

```python
except Exception as e:
    logger.error("ユーザー再読込失敗", error=str(e), user_id=user.user_id)
    return _json_error(401, "AUTH_INVALID", "ユーザーが存在しない")
```

DB 接続断でも全ユーザーが「ユーザーが存在しない」として 401 を受け取る。

**修正案:**

```python
except DbConnectionError:
    return _json_error(503, "SERVICE_UNAVAILABLE", "認証サービスが一時的に利用できない")
except Exception as e:
    logger.error("ユーザー再読込失敗", error=str(e), user_id=user.user_id)
    return _json_error(401, "AUTH_INVALID", "ユーザーが存在しない")
```

---

### 🟡 Minor

#### m-C1: `analysis/ev_strategy.py` — EV 閾値の `threshold=-1.0` が非直感的

**ファイル:** `src/vanguard/analysis/ev_strategy.py`

TOP 確率戦略で `threshold=-999.0`、`threshold=-1.0` を渡す慣例になっているが、「閾値なし（全件対象）」の意味が不明瞭。

**修正案:** `threshold=float("-inf")` または `sentinel = None` でセンチネル値を明示する。

---

#### m-C2: `analysis/milp_selector.py` — CBC 時間上限が過大

**ファイル:** `src/vanguard/analysis/milp_selector.py:7`

`max(1, min(300, round(t)))` で上限 300 秒。3 連単 topk=6 の候補数は 6P3=120 件以下で、実際には 10 秒以内で解ける。タイムアウト発動ケースで「解なし」に誤見える。

**修正案:** 上限を 30 秒に変更する。

---

#### m-C3: `services/inference_engine.py` — ブレンド重み合計の検証なし（§2 と共通）

**ファイル:** `src/vanguard/services/inference_engine.py`

前述 m-P1 と同一。

---

#### m-C4: `services/portfolio_mutation_service.py` — `_avg_stake_from_weekly` のサイレントエラー

**ファイル:** `src/vanguard/services/portfolio_mutation_service.py:216`

```python
except (OSError, json.JSONDecodeError):
    return None  # ログなし
```

週次 JSON 破損の場合にデバッグが困難。

**修正案:** `logger.warning("weekly_file_parse_failed", path=str(path), error=...)` を追加する。

---

#### m-C5: `services/portfolio_mutation_service.py` — TOML 書き込みに JSON 形式を使用

**ファイル:** `src/vanguard/services/portfolio_mutation_service.py:_write_runtime_override_delta()`

```python
lines = [f"{key} = {json.dumps(value, ensure_ascii=False)}" for key, value in sorted(delta.items())]
```

Python の `list` や入れ子 `dict` が含まれる場合、TOML として無効な形式（JSON 構文）で書き込まれる可能性がある。

**修正案:** `tomli_w` ライブラリを使って正規 TOML 形式で書き込む。

---

#### m-C6: `api/routes/predictions.py` — 末尾 `except ValueError: raise` でスタックトレースが露出

**ファイル:** `src/vanguard/api/routes/predictions.py:427`

`evaluate_prediction_endpoint` の最後の `except ValueError as exc: raise` が裸の再 raise。`EVALUATION_NOT_APPLICABLE` / `RACE_MISMATCH` 以外の未知 `ValueError` がスタックトレース付きで 500 として返る。

**修正案:**

```python
raise HTTPException(
    status_code=500,
    detail={"code": "EVALUATION_ERROR", "message": "評価処理でエラーが発生した"},
) from exc
```

---

#### m-C7: `admin_users.py` — `status` パラメータ名がモジュールレベルの `status` をシャドウ

**ファイル:** `src/vanguard/api/routes/admin_users.py:69`

```python
def get_admin_users(
    _admin: ...,
    status: Annotated[UserStatus | None, Query()] = None,  # fastapi.status をシャドウ
) -> AdminUserListResponse:
```

現在は `get_admin_users` 内で `status.HTTP_*` を使っておらず実害はないが、後から追加した際に `AttributeError` が無言で発生する。

**修正案:** `status_filter: Annotated[UserStatus | None, Query(alias="status")] = None`

---

#### m-C8: `analysis/tactic_stake_policy.py` — `_moderate_scale_up` の early return 条件

**ファイル:** `src/vanguard/analysis/tactic_stake_policy.py`

`if s_max < 1.0 - 1e-9: return tickets` で `s_max == 1.0` 時にスケール不要の処理が走る。

**修正案:** `if s_max <= 1.0 + 1e-9: return tickets`

---

### ⚪ Nit

| ファイル | 行 | 内容 |
|----------|-----|------|
| `milp_selector.py` | CBC 設定 | time limit 上限 300s → 30s が現実的（m-C2 と重複） |
| `ev_strategy.py` | docstring | `threshold=-999.0` の意味を docstring に明記 |
| `auth/hmac.py` | 全体 | `jti`（nonce）未実装。内部プロキシ用途なら許容だが将来の拡張余地として記録 |
| `tactic_stake_policy.py` | `_moderate_scale_up` | `s_max <= 1.0 + 1e-9` の条件（m-C8 と重複）|

---

## §5 API・セキュリティ（API & Security）

### ✅ 確認済み問題なし

| 確認項目 | 根拠 |
|----------|------|
| HMAC タイミング攻撃耐性 | `hmac.compare_digest(expected, signature)` で定数時間比較 |
| SQL インジェクション（admin_users.py）| `%s::uuid` のパラメータバインド。PostgreSQL が UUID 形式を強制検証 |
| dev ルートの本番有効化リスク | `dev_ui_enabled` のデフォルトが `False`（コード・環境変数の両方でガード）|
| 廃止 API の 410 Gone | `raise_single_race_gone()` が `410` を返し `Deprecation`/`Sunset`/`Link` ヘッダを付与 |
| I5: preview → commit 2 段階 | `validate_preview_hash` → TTL 検証 → payload 照合 → commit フロー正常 |
| `.env.example` の実シークレット | `change-me` 等はプレースホルダー。`GOOGLE_CLIENT_SECRET=` は空値 |

---

### 🔴 Blocker

#### B-A1: `middleware/auth.py` — `/api/internal/` bypass の設計意図が未文書化

**ファイル:** `src/vanguard/middleware/auth.py:45`

```python
if path.startswith("/api/internal/"):
    return await call_next(request)  # HMAC 検証をスキップ
```

middleware が HMAC 検証をスキップするが、その理由・保護の代替手段がコメントに一切記載されていない。将来 `/api/internal/` 配下に新ルートを追加した開発者が「middleware が保護している」と誤信するリスクがある。

現在は `internal_auth.py` が `hmac.compare_digest` で `X-Vanguard-Internal-Secret` を検証しているため実害はないが、設計安全性のために Blocker として扱う。

**修正案:**

```python
# /api/internal/ は HMAC ミドルウェアをバイパスする。
# 各ルートハンドラが X-Vanguard-Internal-Secret ヘッダを
# _verify_internal_secret() で独自検証すること（internal_auth.py 参照）。
if path.startswith("/api/internal/"):
    return await call_next(request)
```

---

### 🟠 Major

#### M-A1: `middleware/auth.py` / `config.py` — `VANGUARD_AUTH_BYPASS=1` に本番環境ガードなし

**ファイル:** `src/vanguard/middleware/auth.py:59–61`, `src/vanguard/config.py:199–207`

```python
if settings_app_auth.auth_bypass_enabled:
    request.state.user = DevBypassUser().to_context()  # admin 権限
    return await call_next(request)
```

環境変数 `VANGUARD_AUTH_BYPASS=1` を設定するだけで全ユーザーが admin 権限の `DevBypassUser` として認証される。本番環境での誤設定に対するガードが一切ない。

**修正案:**

```python
# config.py に VANGUARD_ENV フィールドを追加
vanguard_env: str = Field(default="development", alias="VANGUARD_ENV")

@property
def is_production(self) -> bool:
    return self.vanguard_env.lower() == "production"

# middleware/auth.py
if settings_app_auth.auth_bypass_enabled:
    if settings_app_auth.is_production:
        raise RuntimeError("VANGUARD_AUTH_BYPASS は本番環境では使用不可")
    request.state.user = DevBypassUser().to_context()
    return await call_next(request)
```

---

#### M-A2 / M-A3: `api/routes/predictions.py` — `refresh_race`・`fetch_job_status` に認証なし

（§1 M-C3, M-C4 と共通 — 前述参照）

---

#### M-A4: `middleware/auth.py` — DB 障害と認証失敗が同一エラーコード

（§1 M-C5 と共通 — 前述参照）

---

#### M-A5: `main.py` — グローバル例外ハンドラ未登録

**ファイル:** `src/vanguard/main.py`

`@app.exception_handler(Exception)` が登録されていない。未捕捉の `Exception` に対して FastAPI がデフォルトレスポンスを返す（uvicorn の `--reload` モードではスタックトレースが含まれる場合がある）。

**修正案:**

```python
from fastapi import Request
from fastapi.responses import JSONResponse

@app.exception_handler(Exception)
async def _generic_error_handler(request: Request, exc: Exception) -> JSONResponse:
    logger.error("未捕捉例外", path=str(request.url.path), exc_info=True)
    return JSONResponse(
        status_code=500,
        content={"code": "INTERNAL_ERROR", "message": "内部エラーが発生した"},
    )
```

---

### 🟡 Minor

#### m-A1: エラーレスポンスのスキーマが不統一

**ファイル:** `src/vanguard/middleware/auth.py:19` vs `src/vanguard/auth/deps.py:16`

- `middleware` は `{"code": ..., "detail": ...}` を直接返す（`JSONResponse`）
- `deps.py` の `HTTPException` は FastAPI が `{"detail": {"code": ..., "message": ...}}` にラップ

クライアント側でパース形式が異なる。

**修正案:** `{"code": ..., "message": ...}` に統一し、middleware も `message` キーに変更する。

---

#### m-A2: `main.py` — デフォルト CORS オリジンに `localhost` がハードコード

**ファイル:** `src/vanguard/main.py:54–62`

```python
_DEFAULT_CORS_ORIGINS = [
    "http://localhost:3000",
    "http://127.0.0.1:3000",
    "http://10.255.255.254:3000",  # WSL 向け
]
```

本番デプロイで CORS のデフォルトオリジンが `localhost` を含むことにより、ローカル開発マシンからのアクセスが意図せず許可される。

**修正案:** 環境フラグが `production` のとき `_DEFAULT_CORS_ORIGINS = []` にし、`VANGUARD_CORS_EXTRA_ORIGINS` で明示的に指定させる。

---

#### m-A3: `main.py` — CORS `allow_methods=["*"]` / `allow_headers=["*"]` が過剰

**ファイル:** `src/vanguard/main.py:68–69`

`allow_credentials=True` との組み合わせで CORS CSRF 攻撃の攻撃面を広げる。

**修正案:**

```python
allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
allow_headers=["Content-Type", "Authorization", AUTH_HEADER],
```

---

#### m-A4: `auth/hmac.py` — トークンリプレイ防止の `jti` なし

**ファイル:** `src/vanguard/auth/hmac.py:34`

TTL=300s + skew=60s の最大 6 分間、盗まれたトークンをリプレイ可能。内部プロキシ用途なら実用上許容範囲。

**修正案（将来的な拡張）:** `jti: uuid.uuid4().hex` をペイロードに追加し、サーバー側でブラックリスト管理する。または TTL を 60s に短縮する。

---

#### m-A5: `.env.example` — APP_DATABASE_URL にパスワードが URL に含まれる形式

**ファイル:** `.env.example:71`

```
VANGUARD_APP_DATABASE_URL=postgresql://vanguard_app:change-me@app-db:5432/vanguard_app
```

コピーした開発者が `change-me` を変更し忘れるリスク。また将来的に URL をログに出力するコードが追加された場合、パスワードが露出する。

**修正案:** 個別変数（`VANGUARD_APP_DB_USER` / `VANGUARD_APP_DB_PASSWORD`）を使う形式に変更することを検討する。

---

#### m-A6: `api/routes/dev.py` — `_require_dev_ui` が依存性注入でない

**ファイル:** `src/vanguard/api/routes/dev.py:32–40`

`_require_dev_ui(request)` が命令的呼び出しのためルート定義に保護が明示されず、OpenAPI ドキュメントにも反映されない。

**修正案:**

```python
def _check_dev_ui(request: Request) -> None:
    _require_dev_ui(request)

# エンドポイントで:
_check: Annotated[None, Depends(_check_dev_ui)]
```

---

#### m-A7: `api/routes/admin_users.py` — `user_id` パスパラメータのアプリ層 UUID 検証なし

**ファイル:** `src/vanguard/api/routes/admin_users.py:78, 106, 127`

`approve_user`・`reject_user`・`patch_user_admin` はアプリ層で `validate_user_id` を呼ばず、PostgreSQL の `%s::uuid` キャストに委ねている。無効 UUID は DB 側でエラーになるが、アプリ層で事前に弾くほうがエラーメッセージを統一できる。

`delete_user_prediction_history` は `_ensure_user_exists_for_purge` で `validate_user_id` を呼んでおり、この不統一が混乱を招く。

**修正案:** 各エンドポイントの冒頭に `validate_user_id(user_id)` を追加するか、Pydantic の `AfterValidator` で UUID 形式を強制する。

---

#### m-A8: CI/CD — `quality:backend` タスクに戦略ゲートチェックが混在

**ファイル:** `.github/workflows/ci.yml`

`uv run task t2-8-l2a-gate-check-ci` が `backend-quality` ジョブに含まれている。CI 失敗の原因が「コード品質問題か戦略閾値問題か」が区別しにくい。

**修正案:** `strategy-gate-check` ジョブを分離し、失敗理由を明確化する。

---

### ⚪ Nit

| ファイル | 内容 |
|----------|------|
| `config.py:AppAuthSettings` | `auth_bypass_enabled` は `return self.auth_bypass` のみのラッパー。将来的にロジック追加の余地はあるが現状は冗長 |
| `.env.example` | `VANGUARD_API_DOCS_ENABLED=0` を本番推奨としてコメントに記載あり。本番テンプレートを別ファイル（`.env.production.example`）として分離することを検討 |

---

## 不変条件（I1〜I7）最終確認

| 条件 | 状態 | 根拠 |
|------|------|------|
| **I1**: Layer1 学習行列への市場列混入禁止 | ✅ 現行本番で準拠 | `layer1_pure=True` パスで `assert_layer1_training_columns_pure()` が必須実行。legacy パス（`include_odds=True`, `layer1_pure=False`）は明示的に「レガシー別枠レーン」として警告ログあり |
| **I2**: 採用ゲート（roi_proxy_corrected≥1.00, max_drawdown≥-0.20, n_bets≥150）| ⚠️ 要注意 | `build_training_dataset.py` の T-30 proxy 問題（M-D1）が `roi_proxy_corrected` 過大評価の原因になりうる |
| **I3**: ガードレールは賭け金・券種配分への乗数のみ | ✅ 準拠 | `auto_halt.py` は `monitoring_only=True`。`staking_mode` 直接変更を行う関数は「レガシー・研究用」とマーク済み |
| **I5**: PRO 設定変更は preview_hash → commit の 2 段階 | ✅ 準拠 | `portfolio_mutation_service.py` の `commit_portfolio_mutation` で正しく実装 |
| **I6**: 新機能は `*_enabled=False` 既定 | ✅ 準拠 | `dev_ui_enabled=False`、`bet_type_spec=False`（本番例外あり）、`ensemble_oof_stacking=False` |
| **I7**: 本番 decision_score_threshold > 0 は Shadow+Gate+合議でのみ | ✅ 準拠 | mutation API の `_FORBIDDEN_DELTA_PORTFOLIO_FIELDS` に `decision_score_threshold` を含む |

---

## 優先修正ロードマップ

### 即時対応（本番リスク）

1. **M-A2/M-A3** — `refresh_race`・`fetch_job_status` に認証追加
2. **M-A1** — `VANGUARD_AUTH_BYPASS` 本番ガード追加
3. **M-C1** — `dd_headroom` 計算式の修正（UI 表示が常に誤値）
4. **M-C2** — 採用ゲートエラーのサイレント pass に logging 追加

### 次スプリント（品質向上）

1. **M-P1** — inner OOF を k-fold から walk-forward に変更（`ensemble_oof_stacking=True` を有効化する前に必須）
2. **M-P2** — `ensemble_oof_stacking=True` 時の推論アーティファクト保存（`stage1_stack_meta.joblib`）
3. **M-D1/M-D2** — T-30 proxy rows の `is_t30_proxy` フラグによる学習除外
4. **M-S1** — EV alpha を `ev_strategy.py` と `portfolio_simulator.py` で統一または差異を文書化
5. **M-A5** — グローバル例外ハンドラの登録

### 中長期（設計改善）

1. **M-S4** — 破産確率の定量的制御（モンテカルロ週次レポート）
2. **m-P3** — Kelly バンクロールの週次更新機構
3. **m-S2** — equity_curve の絶対金額ベース正規化
4. **m-A3** — CORS `allow_methods`/`allow_headers` の絞り込み

---

*本レポートは git ref `fac6a75` 時点のコードに基づく。2026-06-04 時点での本番設定（`layer1_pure=True`, `ensemble=false`）においては Blocker 相当の I1〜I7 直接違反は存在しない。*
