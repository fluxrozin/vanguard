# Doctrine Integration P16 Stage 0 — 理由ラベル正本下書き — 2026-05-25

## 概要

Plan §5.16 Stage 0（W5 目標）の前倒し作業として、§10 合議 #14 に従い `guardrail_reasons` キーと UI ラベルの 1:1 対応表を確定した（**Draft**）。上書き機能は本期実装しない。

## 正本配置

| 層              | パス                                                       | 状態           |
| --------------- | ---------------------------------------------------------- | -------------- |
| 仕様            | `docs/spec/webui-guide.md` §3.4                            | Draft          |
| Frontend 定数   | `frontend/src/constants/no-bet-labels.ts`                  | Draft          |
| API reason code | `src/vanguard/models/prediction.py` `NO_BET_REASON_LABELS` | Stable（既存） |

## guardrail_reasons（日次 auto-halt）

| キー                            | UI ラベル                      | 発火元                 |
| ------------------------------- | ------------------------------ | ---------------------- |
| `daily_stop_loss_rate`          | 日次損失率上限到達（当日停止） | `meta_model_runner.py` |
| `daily_stop_consecutive_losses` | 連敗上限到達（当日停止）       | 同上                   |

## guardrail 監視（週次・値付きプレフィックス）

| プレフィックス     | UI ラベル              | 例                               |
| ------------------ | ---------------------- | -------------------------------- |
| `rolling_sharpe`   | ローリング Sharpe 警戒 | `rolling_sharpe=0.412 < 0.500`   |
| `rolling_mean_roi` | ローリング ROI 警戒    | `rolling_mean_roi=0.980 < 1.000` |

数値部分は UI に**表示しない**（Plan §5.16.2）。種別ラベルのみ出す。

## 週次 rollback / no_bet reason（shrink インジケータ）

| reason キー                                | UI ラベル                         |
| ------------------------------------------ | --------------------------------- |
| `rollback_status_ok`                       | ロールバック警戒なし              |
| `rollback_roi_streak_warn`                 | ROI 劣化 2 週連続（縮退継続）     |
| `rollback_guardrail_streak_warn`           | ガードレール 2 週連続（縮退継続） |
| `rollback_guardrail_streak`                | ガードレール 3 週連続             |
| `rollback_roi_streak_and_guardrail_streak` | ROI・ガードレール複合停止         |
| `no_bet_rate_warn_streak`                  | 見送り率 2 週連続警戒             |
| `no_bet_rate_stop_streak`                  | 見送り率 2 週連続停止             |
| `consecutive_no_bet_races_warn`            | 連続見送りレース警戒              |

## Portfolio 内部 reason（race_decision CSV）

| コード               | UI ラベル        |
| -------------------- | ---------------- |
| `min_race_ev`        | 期待値ゲート未達 |
| `min_confidence_gap` | 信頼度差不足     |
| `max_bet_per_day`    | 日次予算上限到達 |
| `no_candidate`       | 購入候補なし     |

完全一覧は `frontend/src/constants/no-bet-labels.ts` の `PORTFOLIO_NO_BET_REASON_LABELS` を正本とする。

## follow-up（2026-05-26）

EV ゲート系の API / UI ラベルを **「優位性が低い」** に統一した（旧「弱い」禁止）。スナップショット JSON 読込時は `refresh_no_bet_display_labels()` で再生成する。仕様正本: `webui-guide.md` §5.2 / §9.9.2、`api-and-data-contract.md` §5.5。

## API no_bet_reason_code（既存・変更なし）

`prediction.py` の `NoBetReasonCode` → 日本語ラベルは API が `no_bet_reason_label` として返す。Frontend は API 応答を優先し、定数はフォールバックと monitoring 向けに使う。

## 未了（Stage 1 以降）

- [ ] `prediction_service.py` から portfolio 内部 reason → `no_bet_reason_code` マッピング拡張
- [ ] OpenAPI `no_bet_label` フィールド追加 + 型生成
- [ ] `prediction-result-card.tsx` で定数フォールバック配線
- [ ] shrink フェーズインジケータ（dashboard ヘッダ）
- [ ] W10 運用者試用 evidence

## 判定

| 項目             | 状態              |
| ---------------- | ----------------- |
| #14 1:1 対応表   | ✅ Draft          |
| 上書き機能なし   | ✅ 合議確定       |
| 仕様 PR レビュー | ⏳ W5 前          |
| Stable 格上げ    | ⏳ Stage 4（W11） |
