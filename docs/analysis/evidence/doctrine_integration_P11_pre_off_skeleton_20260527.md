# Doctrine Integration P11 — Pre-Off 骨格 — 2026-05-27

## 概要

Plan §5.11 に従い `DecisionInputContract` クラスと Pre-Off 列定数を `decision_contract.py` に追加した。

## 実装

| 項目     | 内容                                                              |
| -------- | ----------------------------------------------------------------- |
| 列定数   | `body_weight_today_z` / `odds_flow_signed` / `paddock_note`       |
| 契約     | `PRE_RACE_FEATURES` / `PRE_OFF_FEATURES` / `POST_RACE_FEATURES`   |
| ガード   | `assert_legal_input` — post-race 列混入で `ValueError`            |
| 寄与上限 | `assert_pre_off_contribution_cap` — 合計 0.20 超過で `ValueError` |

## 検証

```bash
uv run pytest tests/unit/test_decision_contract.py -q -k "decision_input_contract"
```

## 完了（2026-05-27 follow-up）

- [x] `body_weight_today_z` / `odds_flow_signed` の decision_dataset 書き出し — [connect](./doctrine_integration_P11_pre_off_connect_20260527.md)
- [x] `decision_scorer` Pre-Off 配線 + 寄与上限 0.20

## 未完了（本番）

## 参照

- `docs/spec/layer1-decision-layer-spec.md` §3.1
- Plan §5.11
