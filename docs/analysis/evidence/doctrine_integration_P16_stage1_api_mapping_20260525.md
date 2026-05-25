# Doctrine Integration P16 — Stage 1 API マッピング — 2026-05-25

## 概要

Portfolio 内部見送り reason → API `no_bet_reason_code` のマッピング（Plan §5.16 Stage 1）。

## 完了

- `src/vanguard/models/portfolio_no_bet_reason.py` — `resolve_no_bet_reason_code` / `parse_portfolio_no_bet_reason_field`
- `src/vanguard/models/prediction.py` — `NoBetReasonCode` 14 値追加 + ラベル・次アクション
- `src/vanguard/services/prediction_service.py` — NO_BET 時に resolver 適用
- `tests/unit/models/test_portfolio_no_bet_reason.py` PASS

## PR 前タスク

- [ ] `uv run task api:export-openapi` → `npm --prefix frontend run types:generate:api`
- [ ] `prediction-result-card.tsx` で API ラベル優先表示の回帰確認

## 未着手（Stage 2）

- shrink フェーズインジケータ（dashboard ヘッダ）
- 理由ラベル Badge コンポーネント分離
