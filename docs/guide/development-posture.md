# 開発姿勢 — 本番運用なしモード

## 目的

本書は **2026-06-08 時点で本番運用（実資金・週次本番レーン）を行っていない** ことを正本とし、関連ドキュメント全体の読み方と変更手順を統一する。

**本番運用を再開するとき**は、本書 §4 の手順で運用昇格フローを再有効化する。

---

## 1. 現状の宣言

| 項目           | 状態（2026-06-09）                                                                                             |
| -------------- | -------------------------------------------------------------------------------------------------------------- |
| **本番運用**   | **なし** — 実資金での週次本番レーン・NAS 本番同期を必須としない                                                |
| **開発主軸**   | **計画キュー完走** — Phase T 能動 · P1 研究 · P2 開発は **2026-06-09 クローズ**。次テーマは **合議で計画起票** |
| **変更の昇格** | **運用を経て本番へ** の手順は **現時点では不要**                                                               |

`docs/analysis/evidence/` の過去記録（P0-A 完走 · Gate forward · prod GO 等）は **当時の判断の履歴** である。現行の開発優先度の正本は **本書** · [`strategy-and-roadmap.md`](strategy-and-roadmap.md) · [`execution-backlog.md`](execution-backlog.md) とする。**evidence を遡及改訂しない**。

---

## 2. 開発モードでの変更フロー（正本）

```text
[仕様・設計の固定]
       ↓
[実装 + 品質サイクル（lint / format / type / test）]
       ↓
[オフライン検証（BT · WF · shadow · holdout）]
       ↓
[採用 GO/NO-GO（T-G6 · 採用ゲート数値等）]
       ↓
（将来）本番運用再開時のみ → §4 の運用昇格フロー
```

### 2.1 開発中に直接進めてよいこと

1. **コード・テスト・型**の変更（`uv run task quality:backend` 等）
2. **開発用 TOML / フラグ**での BT · shadow 比較（Gate 合議・層 A 週次を待たない）
3. **Phase T オプション**（sealed_2026Q3 · Release C）— 能動レーン完走後は **任意**。**正式 T-G6 は waived**（[`v39_u2_lanes_waived_20260609.md`](../analysis/evidence/v39_u2_lanes_waived_20260609.md)）
4. **未反映実装**（zone_filter · Firm α · Decision Shadow 等）の研究レーン検証
5. **Web UI / API** の開発環境での検証（Operator 試用観察 · forward 目視は不要）
6. **ドキュメント**（spec / guide / overview）の実装同期

### 2.2 現時点で必須としないこと（運用昇格フロー）

| 手順                                     | 旧ドキュメント上の名称  | 開発モードでの扱い                          |
| ---------------------------------------- | ----------------------- | ------------------------------------------- |
| 週次 P0-A 全鎖                           | 新週到達後の必須ゲート  | **任意** — 検証に当該週データが要るときのみ |
| Doctrine 層 A forward                    | W1–W4 週次本番 + Shadow | **保留** — Gate 正式カウント不要            |
| Gate 1〜4 正式合議                       | 本番 TOML 反映の前提    | **保留** — 開発用設定で直接試す             |
| 日次 forward 週プローブ                  | DB 到着監視（運用目的） | **任意** — 研究データ待ちの確認に限り可     |
| Release B 手動購入ログ                   | 実開催日の実験運用      | **スキップ** — 本番運用再開時に検討         |
| AUD-26 等の本番観察                      | 試用 GO 後 1〜2 週監視  | **スキップ**                                |
| NAS / 本番 `artifacts/models` 同期       | 別ホスト本番整合        | **スキップ** — 開発ホストで完結             |
| `results-history` §6 週次追記            | P0 完走の節目要約       | **節目の設計変更時のみ**（週次不要）        |
| shrink / `recommended_action` 運用ゲート | 週次停止判定            | **参照のみ** — 開発ブロッカーにしない       |

### 2.3 引き続き有効な規律

以下は本番運用の有無にかかわらず維持する。

1. **データリーク防止** — [`feature-selection-protocol.md`](../spec/feature-selection-protocol.md) · Layer1 純粋契約
2. **採用ゲート数値** — BT / holdout での ROI · DD · n_bets（[`strategy-and-roadmap.md`](strategy-and-roadmap.md)）
3. **品質サイクル** — [`quality-cycle.mdc`](../../.cursor/rules/quality-cycle.mdc)
4. **機密情報** — `.env` · コミット禁止（[`security.mdc`](../../.cursor/rules/security.mdc)）
5. **Phase T 禁止** — holdout 適応チューニング · c8 本番候補扱い · 緊急本番載せ替え（[`v38_phase_t_strong_l1_rebuild.md`](../history/plans/phase-remediation/v38_phase_t_strong_l1_rebuild.md)）

---

## 3. ドキュメントの読み替え

本番運用前提で書かれた節は、**手順の保管庫**として残し、**現行の開発キュー**は次を正本とする。

| 読みたいこと         | 正本（開発モード）                                                                                                                                                                                                    |
| -------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| いま何を進めるか     | [`execution-backlog.md`](execution-backlog.md) 冒頭 · 本書 §2                                                                                                                                                         |
| 中長期方針           | [`strategy-and-roadmap.md`](strategy-and-roadmap.md)                                                                                                                                                                  |
| Phase T 手順         | [`v38_phase_t_strong_l1_rebuild.md`](../history/plans/phase-remediation/v38_phase_t_strong_l1_rebuild.md) · [`phase_t_strong_l1_rebuild_checklist.md`](../analysis/checklists/phase_t_strong_l1_rebuild_checklist.md) |
| 週次運用（将来用）   | [`operations-guide.md`](operations-guide.md) — **本番再開時に有効化**                                                                                                                                                 |
| Doctrine Gate / 層 A | [`doctrine-integration-checklist.md`](../history/plans/doctrine-integration/doctrine-integration-checklist.md) — **§0.0 保留** · 本文は参照用                                                                         |
| 過去の運用記録       | `docs/analysis/evidence/` · [`results-history.md`](../history/results-history.md) §6 — **履歴**                                                                                                                       |

### 3.1 用語の読み替え（一覧）

| ドキュメント上の表現               | 開発モードでの意味                                               |
| ---------------------------------- | ---------------------------------------------------------------- |
| 「今週の優先タスク」               | 開発キュー（運用週次ではない）                                   |
| 「DB 待ち」                        | その検証に週データが要るときだけ待つ                             |
| 「層 A forward PASS」              | スキップ（将来本番開始時に再開）                                 |
| 「本番 TOML 未反映」               | 開発用設定で BT 検証可能                                         |
| 「Release B 手動購入ログ運用待ち」 | スキップ                                                         |
| 「Gate 1 セッション B」            | スキップ                                                         |
| 「conditional_active」             | **履歴用語** — 能動レーンは **active_lane_closed**（2026-06-09） |

---

## 4. 本番運用を再開するとき

1. 本書の **§1 現状** を「本番運用あり」に更新する（日付を明記）
2. [`strategy-and-roadmap.md`](strategy-and-roadmap.md) · [`execution-backlog.md`](execution-backlog.md) の開発モード注記を同期解除する
3. [`operations-guide.md`](operations-guide.md) §3 を **必須ゲート**として再有効化する
4. [`doctrine-integration-checklist.md`](../history/plans/doctrine-integration/doctrine-integration-checklist.md) §0.0 保留を解除し、層 A / Gate の未消化項目を再開する
5. `forward_week_probe_latest.json` · P0-B.1 プレースホルダ週を現行 ISO 週に合わせる
6. [`docs-sync.md`](docs-sync.md) トリガー表どおり、P0 完走 · prod GO 時に §6 · evidence を追記する

---

## 5. 開発優先キュー（2026-06-09 改定 · 能動レーン完走）

| 優先   | 内容                                                                        | 種別                                                                                                                                            |
| ------ | --------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------- |
| **—**  | **Phase T 能動レーン** — show/top3 v2c · T6-proxy · P0 ablation             | ✅ **2026-06-09 完走**（正式 T-G6 不要 — [改定 evidence](../analysis/evidence/phase_t_plan_amendment_proxy_closure_no_sealed_tg6_20260609.md)） |
| **P1** | **研究・記録レーン** — BT · Phase M · OTP-E · P5-1 棚上げ                   | ✅ **2026-06-09 完走**                                                                                                                          |
| **P1** | 品質サイクル（変更ごと）                                                    | 常時                                                                                                                                            |
| **P2** | **開発レーン** — 未反映実装 AUD-6〜10 クローズ · 新機能 · UI（開発用 TOML） | ✅ **2026-06-09 完走**（Gate / sealed holdout 不要）                                                                                            |
| P2     | **心理吸収 #19–#21** · **DEV-1〜4** · DOC 同期 · 軽量運用                   | ✅ **2026-06-09** 完走                                                                                                                          |
| **—**  | **正式 T-G6** · sealed_2026Q3 · Release C · R5-final audit                  | **waived** — [evidence](../analysis/evidence/v39_u2_lanes_waived_20260609.md) · T-G6-proxy 完走で足りる                                         |
| **—**  | 週次 P0-A · 層 A · Gate 正式 · Release B 実運用                             | **保留**（§2.2）                                                                                                                                |

詳細 ID: [`execution-backlog.md`](execution-backlog.md) · Phase T 履歴: [`v38_phase_t_strong_l1_rebuild.md`](../history/plans/phase-remediation/v38_phase_t_strong_l1_rebuild.md) · 横断同期: [`doc_cross_sync_post_closure_20260609.md`](../analysis/evidence/doc_cross_sync_post_closure_20260609.md)。

---

## 5.1 次四半期開発計画（2026-06-09 起票）

正本: [`v39_quarterly_development_plan_2026q3.md`](../plan/active/v39_quarterly_development_plan_2026q3.md) · チェックリスト: [`v39_quarterly_checklist.md`](../plan/active/v39_quarterly_checklist.md)

| 子計画 | 内容                                                                                                                  | 状態                                                                                                         |
| ------ | --------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------ |
| **U1** | [`v39_combo87106_shadow_deepening_plan.md`](../plan/active/v39_combo87106_shadow_deepening_plan.md) — COMBO 追加 BT   | ✅ **2026-06-09 完走**                                                                                       |
| **U2** | [`v39_data_triggered_optional_lanes_plan.md`](../plan/active/v39_data_triggered_optional_lanes_plan.md) — OOF / Q3 DB | **waived**（[evidence](../analysis/evidence/v39_u2_lanes_waived_20260609.md)）                               |
| **U3** | 四半期レビュー（本計画 §4）                                                                                           | ✅ **2026-06-09 完走** — [minutes](../analysis/evidence/v39_u3_quarterly_review_council_minutes_20260609.md) |
| **U4** | Phase T プリセットラインアップ再設計 · CB monitor_only                                                                | ✅ **2026-06-11 完走** — [U4 closure](../analysis/evidence/phase_t_u4_lane_closure_20260611.md) · 開発反映済 |

**本番 TOML 自動反映なし** — 開発 Shadow · evidence · API/UI 開発反映のみ。

---

## 6. 関連正本の同期義務

開発姿勢（本番運用の有無）を変えたときは、最低限次を同時更新する。

- 本書
- [`strategy-and-roadmap.md`](strategy-and-roadmap.md)
- [`execution-backlog.md`](execution-backlog.md)
- [`operations-guide.md`](operations-guide.md) §1
- [`docs/README.md`](../README.md)
- [`docs/overview/10-safety-limits-and-roadmap.md`](../overview/10-safety-limits-and-roadmap.md)
- [`docs/plan/README.md`](../../docs/plan/README.md)
- [`.cursor/rules/docs-sync.mdc`](../../.cursor/rules/docs-sync.mdc)

トリガー定義: [`docs-sync.md`](docs-sync.md) §2「開発姿勢の変更」。
