# データ待ち — 研究レーン長時間 BT バッチ — 2026-06-23

## 要点

- **許可**: ユーザー明示 — 長時間 BT / Optuna 実行可
- **目的**: J9「研究レーン（許可付き BT）」および Y1 月次保守の前倒し実行
- **本番 TOML 自動反映**: **禁止**（全件 `production_toml_change: false`）

## 実行サマリ

| #   | タスク                      | 所要    | 結果                                                           | 証跡                                                                                                                       |
| --- | --------------------------- | ------- | -------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------- |
| 1   | COMBO-87106 round 8         | ~8 分   | **CONTINUE_OBSERVATION**                                       | [`combo87106_observation_20260623_round8.md`](./combo87106_observation_20260623_round8.md)                                 |
| 2   | preset trial round 10       | ~7.7 分 | **CONTINUE_OBSERVATION**（初回 REVIEW_REQUIRED → 是正後 PASS） | [`stage1_preset_trial_observation_20260623_round10.md`](./stage1_preset_trial_observation_20260623_round10.md)             |
| 3   | deploy shadow pilot round 5 | 即時    | **CONTINUE_OBSERVATION**                                       | [`stage1_deploy_shadow_pilot_observation_20260623_round5.md`](./stage1_deploy_shadow_pilot_observation_20260623_round5.md) |
| 4   | FPA004 性能監査             | ~3 分   | **continue_review**                                            | `docs/review/20260623_u4_production_performance_audit_fpa004/`                                                             |
| 5   | FPA003 性能監査             | ~4.8 分 | **continue_review**                                            | `docs/review/20260623_five_presets_performance_audit_fpa003/`                                                              |
| 6   | zone_share forward 集計     | 即時    | **10 週** · anchor 内 7 週                                     | `analysis:summarize-doctrine-zone-share` 出力                                                                              |

ログ: `/tmp/combo87106_round8.log` · `/tmp/preset_round10.log` · `/tmp/fpa004.log` · `/tmp/fpa003.log`

## COMBO round 8 ハイライト

| 指標             | 値                                    |
| ---------------- | ------------------------------------- |
| 積極 ROI         | **118.4%**（firm_bounded **118.3%**） |
| 積極差分         | **+0.0pp**（±5pp 内）                 |
| OOF バックアップ | `20260623T134435Z`                    |
| 判定             | **CONTINUE_OBSERVATION**              |

## preset round 10 ハイライト

| preset  | 再現                     | 備考                                                           |
| ------- | ------------------------ | -------------------------------------------------------------- |
| 堅実    | PASS（是正後）           | 初回 FAIL は psych v1 意味変更 · `bt_psych_profile=off` で再現 |
| 参戦 L4 | PASS                     | ±0.0pp                                                         |
| 推奨    | **CONTINUE_OBSERVATION** | 本番差替なし                                                   |

## 7 月定例との関係

Y1 checklist（施行日 **2026-07-06**）の round 8/10/5 · FPA は **2026-06-23 に前倒し完走**。7/6 はサマリ再確認または round インクリメントのみとする。

## 更新履歴

| 日付       | 内容                                                      |
| ---------- | --------------------------------------------------------- |
| 2026-06-23 | 初版 — 完走                                               |
| 2026-06-23 | preset round 10 初回 FAIL を psych プロファイル是正で解消 |
