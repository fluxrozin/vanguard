# v39 次四半期開発計画 — 2026 Q3（計画キュー完走後）

Status: **closed**（2026-06-09 — U3 合議完走 · [minutes](../../analysis/evidence/v39_u3_quarterly_review_council_minutes_20260609.md)）  
Related: [`development-posture.md`](../../../docs/guide/development-posture.md) · [`execution-backlog.md`](../../../docs/guide/execution-backlog.md) · [`doc_cross_sync_post_closure_20260609.md`](../../../docs/analysis/evidence/doc_cross_sync_post_closure_20260609.md) · [`v38_phase_t_strong_l1_rebuild.md`](../../history/plans/phase-remediation/v38_phase_t_strong_l1_rebuild.md)

**開発姿勢**: **本番運用なし** — 本計画の成果は **開発用 TOML / オフライン BT / evidence** に留め、Gate · 層 A · 本番 TOML 自動反映は **行わない**（本番再開時に再評価）。

---

## 0. 文書の目的

Phase T 能動 · P1 研究 · P2 開発が **2026-06-09 に完走**したあと、**2026-07 〜 2026-09（Q3）** に進める開発テーマを束ねる **傘計画**である。

### 0.1 本書が答える問い

1. **Q3 に何を進めるか** — 3 本の子計画（COMBO 深掘り · データ待ちオプション · 四半期レビュー）の優先順
2. **何を進めないか** — 本番昇格 · holdout 適応 · c8 本番候補化
3. **いつ合議するか** — **2026-09 以降**の四半期レビューで採否を固定する

### 0.2 子計画（正本）

| ID     | 計画書                                                                                     | 種別                     | トリガ                   |
| ------ | ------------------------------------------------------------------------------------------ | ------------------------ | ------------------------ |
| **U1** | [`v39_combo87106_shadow_deepening_plan.md`](./v39_combo87106_shadow_deepening_plan.md)     | **即時着手可**           | なし（開発 Shadow BT）   |
| **U2** | [`v39_data_triggered_optional_lanes_plan.md`](./v39_data_triggered_optional_lanes_plan.md) | **waived**（2026-06-09） | —                        |
| **U3** | 本書 §4 四半期レビュー                                                                     | **合議**                 | **2026-09 以降**（目安） |

チェックリスト: [`v39_quarterly_checklist.md`](./v39_quarterly_checklist.md)

---

## 1. 背景

| 事実                                   | 意味                                                                |
| -------------------------------------- | ------------------------------------------------------------------- |
| 計画上の必須キューは **空**            | 新テーマは **明示的な計画起票** が必要                              |
| COMBO-87106 は **+101.3pp**（eval 窓） | 単発 BT では不十分 — **感度・安定性** を追加検証する                |
| sealed_2026Q3 · 6月 OOF は **未到着**  | 正式 T-G6 · R5-final は **オプション** — 能動レーン再開条件ではない |
| 本番 TOML 未反映（AUD-6〜10）          | 開発 Shadow で検証を続け、**本番再開時**に Gate 再評価              |

---

## 2. Q3 優先順（提案）

| 週次目安     | レーン   | 内容                                     | ブロッカー             |
| ------------ | -------- | ---------------------------------------- | ---------------------- |
| **即時**     | **U1**   | COMBO-87106 追加 BT（感度 · early/late） | ✅ **2026-06-09 完走** |
| ~~随時~~     | ~~U2-A~~ | ~~6月 OOF → R5-final~~                   | **waived**             |
| ~~随時~~     | ~~U2-B~~ | ~~Q3 DB → T-G6~~                         | **waived**             |
| **2026-09+** | **U3**   | 四半期合議 · 2026 Q4 計画 · 本番再開要否 | 合議日程               |

**並行禁止（同一 holdout）**: sealed_2026Q3 を **fit/tuning** に使わない。U2-A と U2-B は **記録目的が異なる** が、どちらも **採用判断を変えない**（v38 · Phase R 禁止事項を継承）。

---

## 3. スコープ

### 3.1 In scope

- U1 COMBO 深掘り BT · evidence 固定
- U2 データ到着時の **手順どおり** 実行（封印 · audit · 正式 T-G6 評価）
- U3 四半期レビュー議事録 · 次期計画（`docs/plan/active/v40_*.md` 起票可否）

### 3.2 Out of scope

- 週次 P0-A · 層 A forward · Gate 1–4 正式（**本番再開まで**）
- Release B **実開催** · 手動購入ログ運用
- Decision `threshold>0` 本番投入
- c8 本番候補扱い · 緊急本番載せ替え
- 逆順馬単 R3/R4 · v31 E5 再開

---

## 4. 四半期レビュー（U3 · 2026-09 以降）

### 4.1 合議で決めること

1. **COMBO-87106** — 開発 Shadow **継続 / 棚上げ / 本番再開時に Gate 候補化**
2. **U2 実行結果** — R5-final audit · T-G6（実施済みの場合）の **記録のみ確認**
3. **本番運用再開** — [`development-posture.md`](../../../docs/guide/development-posture.md) §4 を実行するか
4. **2026 Q4 計画** — 新 Phase 起票（v40）の要否

### 4.2 合議前に揃える evidence

| 領域 | 期待成果物                                                               |
| ---- | ------------------------------------------------------------------------ |
| U1   | `combo87106_shadow_deepening_YYYYMMDD.md` · JSON 正本                    |
| U2-A | `phase_r_r5_q_asset_reconnect_final_YYYYMMDD.md`（**採用判断変更なし**） |
| U2-B | sealed 封印 evidence · T-G6 結果（任意）                                 |
| 品質 | 各バッチ後 `uv run task quality:backend` PASS                            |

### 4.3 合議後の doc 同期

- [`development-posture.md`](../../../docs/guide/development-posture.md) §5.1
- [`execution-backlog.md`](../../../docs/guide/execution-backlog.md) 次アクション節
- [`doctrine-integration-checklist.md`](../../history/plans/doctrine-integration/doctrine-integration-checklist.md) §6（必要時）
- **本番再開可決時のみ** — `operations-guide` §3 再有効化 · §6 追記

---

## 5. 採用ゲート（開発モード · 共通）

[`strategy-and-roadmap.md`](../../../docs/guide/strategy-and-roadmap.md) の North Star を維持する。

- `roi_proxy_corrected >= 1.00`（回収率 100% 以上）
- `max_drawdown >= -0.20`（単券種）/ `>= -0.30`（複合）
- `n_bets >= 150`
- early/late · 月別の **符号一致**（U1 深掘りで必須）

**U1/U2 いずれも PASS だけでは本番 TOML 反映しない。**

---

## 6. 関連正本

| 用途            | パス                                                                                                                                 |
| --------------- | ------------------------------------------------------------------------------------------------------------------------------------ |
| COMBO 初回 BT   | [`phase_p1_unreflected_impl_closure_20260609.md`](../../../docs/analysis/evidence/phase_p1_unreflected_impl_closure_20260609.md)     |
| Shadow TOML     | `configs/portfolio/budget_profile_5000_180000_shadow_combo_firm_zone_race_kelly.toml`                                                |
| firm_bounded    | `artifacts/portfolio_opt/firm_bounded_20260527/best_portfolio_config.toml`                                                           |
| Q3 holdout 設計 | [`phase_t_t0_release_c_holdout_design_20260609.md`](../../../docs/analysis/evidence/phase_t_t0_release_c_holdout_design_20260609.md) |
| R5-final 準備   | [`phase_r_r5_final_readiness_20260605.md`](../../../docs/analysis/evidence/phase_r_r5_final_readiness_20260605.md)                   |

---

## 7. 改訂履歴

| 日付       | 内容                                                                                                                                                                    |
| ---------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 2026-06-09 | 初版起票                                                                                                                                                                |
| 2026-06-09 | U3 合議完走 — [`v39_u3_quarterly_review_council_minutes_20260609.md`](../../../docs/analysis/evidence/v39_u3_quarterly_review_council_minutes_20260609.md) · **closed** |
