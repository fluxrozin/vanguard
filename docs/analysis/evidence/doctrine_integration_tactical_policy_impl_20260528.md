# TacticalPolicy 導入 — 戦術プリセット ③ 層接続 — 2026-05-28

> **2026-05-30 追補**: 本証跡は **2026-05-28 時点の legacy 経路**を記録する。v2 正本は [`TacticProfile`](../../../src/vanguard/services/tactic_profile.py) + [`tactic_race_selector`](../../../src/vanguard/analysis/tactic_race_selector.py) + [`tactic_stake_policy`](../../../src/vanguard/analysis/tactic_stake_policy.py) である。OOF 最新: [`tactic_preset_redesign_oof_20260530.md`](./tactic_preset_redesign_oof_20260530.md)。

## 背景

ゼロベース検討のうえ、枠組み（標準＋3・PRO/PLAY・不変4要素）は維持し、中身を **② リスク束 + ③ 券種・目的関数** に拡張する方針で実装した。§10 #23（リスクダイヤルのみ）は **③ 接続により上書き**する（本証跡を正本）。

## 設計

| 層       | 担当                                                         | モジュール                                 |
| -------- | ------------------------------------------------------------ | ------------------------------------------ |
| ② 賭け金 | 予算・点数・ERI・カバー通過                                  | `build_single_race_option_presets`（既存） |
| ③ 券種   | ◎○△✗ → `w_*` 正規化重み                                      | `tactical_policy.py`                       |
| ③ EV     | ✗ / △ の閾値加算                                             | 同上（`ev_threshold_*` リクエスト上書き）  |
| 目的関数 | `min_drawdown` / `max_hit_frequency` / `max_expected_profit` | `single_race_objective_*_weight`           |

**スコープ**: `conservative` / `diversify` / `aggressive` のみ。`standard`・週次 TOML・`gamble`（PLAY）は不変。

## マトリクス正本

`webui-guide.md` §9.4.5.2a と同一（Vol.III §07）。

## コード

- `src/vanguard/services/tactical_policy.py` — `TacticalPolicy` / `get_tactical_policy` / `apply_tactical_policy_to_portfolio_params`
- `src/vanguard/services/prediction_service.py` — `_apply_pro_race_tactic_preset` が②の後に③を適用
- `tests/unit/services/test_tactical_policy.py`

## 不変要素（触らない）

- Layer1 予測
- ¼ Kelly（`kelly_fraction`）
- ④ ガードレール
- 週次 Optuna 正本 TOML（標準経路）

## 検証

```bash
uv run pytest tests/unit/services/test_tactical_policy.py -q
uv run pytest tests/unit/test_prediction_api.py -k "pro_race_tactic" -q
```

## OOF プリセット BT 証跡（2026-05-28 再実行）

TacticalPolicy 反映後の 4 戦術比較・連敗参照: [preset BT rerun](./doctrine_integration_tactical_policy_preset_bt_20260528.md) · `artifacts/monitoring/preset_backtest_milp.json`

```bash
uv run task analysis:build-preset-backtest-milp
uv run task analysis:build-performance-dashboard
```

## 関連

- [§10 #23 リスクダイヤル議事録](./doctrine_integration_s10_23_tactic_risk_dial_council_minutes_20260528.md)（② のみの初期可決）
- `webui-guide.md` §9.4.5.2
