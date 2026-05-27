# Doctrine Integration P3 — Prod GO 合議準備パック — 2026-05-27

## 1. 目的と位置づけ

| 項目   | 内容                                                                                                                                                                                                 |
| ------ | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 対象   | **P3 signed KL × Zone 6 マス** の本番 Portfolio 注入（`kl_filter_enabled=true`）                                                                                                                     |
| 判定者 | 運用責任者 + モデル責任者 + 思想責任者                                                                                                                                                               |
| 正本   | Plan §5.3 / §7.2 W5–W6、checklist §2・§3.2.1、runbook §3                                                                                                                                            |
| 本書   | **合議前配布用**。決議は [議事録](./doctrine_integration_gate2_p3_council_minutes_20260527.md) / [ballot](./doctrine_integration_gate2_p3_council_ballot_20260527.md) に記録する                   |
| 先例   | Gate 1 セッション A G1-A2（⅛ Kelly Prod GO）— [P1 prod go](./doctrine_integration_P1_prod_go_20260525.md) / [Gate1 minutes](./doctrine_integration_gate1_council_minutes_20260525.md)            |

**スコープ外（本合議では判定しない）**

- Gate 2 **正式通過判定**（P4 Firm / P12 / P6 n_bets 等の全条件）— 層 A forward 週到達後
- P5 / P8 / P11 **本番 threshold>0** — P3 Prod GO 可決後に別途着手判定

**既完了の関連合議**

- Gate 1 セッション A（2026-05-25）— ⅛ Kelly Prod GO 可決
- Gate 2 部分合議 P6 SKIP waiver（2026-05-27）— P6 Prod GO は延期

---

## 2. 背景 — なぜ今 Prod GO か

| 項目           | 内容                                                                                                                                  |
| -------------- | ------------------------------------------------------------------------------------------------------------------------------------- |
| 実装           | Merge GO 済 — [P3 merge go](./doctrine_integration_P3_merge_go_20260525.md)                                                         |
| 層 B Shadow 4w | mid w10–w13 **4/4 PASS** — [P3 shadow 4w](./doctrine_integration_P3_shadow_4w_20260527.md)                                          |
| 採用ゲート     | n_bets −14（4.6% 減）・過剰 skip なし・Cell C- skip 観測・`p3_mid4_shadow.pass: true`                                               |
| 計算時間       | w10 比 **1.02×**（≤1.3×）— [P3 layer B supplement](./doctrine_integration_gate2_p3_layer_b_supplement_20260527.md)                  |
| Cell B+ ROI    | mid4 で 1/4 週改善・平均 delta **+0.0029**（弱いがプラス・層 B 参考）— 同上                                                        |
| 本番現状       | `artifacts/portfolio_opt/best_portfolio_config.toml` に **`kl_filter_enabled=true`**（2026-05-27 Prod GO 可決済） |
| 層 A           | w23–w26 **DB 0 行** — forward 週未到達のため Gate 2 正式は延期のまま                                                                |

**合議の位置づけ**: P1 前倒し Prod GO と同様、**層 B 4 週 PASS を根拠に本番フラグ ON** を可決する。Gate 2 正式の P3 残条件（Cell A- 事後・Zone Brier/ECE）は **forward 監視に委ねる waiver** を併せて決議する。

---

## 3. 決議事項一覧

| ID          | 論点                                                                                         | 推奨案   | 根拠                                                                                    |
| ----------- | -------------------------------------------------------------------------------------------- | -------- | --------------------------------------------------------------------------------------- |
| **G2-P3-1** | 本番 `best_portfolio_config.toml` に `kl_filter_enabled=true` を反映する（**Prod GO**）      | **可決** | 層 B mid4 Shadow PASS；rollback 手順 runbook §3.6                                       |
| **G2-P3-2** | Gate 2 正式 P3 残条件 #1（Cell A- 事後不的中）を **forward 監視 waiver** とする              | **可決** | 層 B で A- 専用券 0 件；SKIP 方向は C- skip で間接確認済                                |
| **G2-P3-3** | Gate 2 正式 P3 残条件 #4（Zone Brier/ECE ≥ 現行）を **forward 監視 waiver** とする           | **可決** | P2 zone_share WF 層 B 同等；KL filter は portfolio 層のみで Layer1 Brier 不変           |
| **G2-P3-4** | P5 / P8 / P11 **着手判定**を P3 Prod GO 可決後に実施可能とする                               | **可決** | checklist §2 依存関係；本番 threshold>0 は P5 別合議                                    |
| **G2-FULL** | Gate 2 正式通過判定                                                                          | **延期** | 層 A forward 待ち — [gate2 formal prep](./doctrine_integration_gate2_formal_prep_20260527.md) |

### 3.1 G2-P3-1 否決案の整理

| 案  | 内容                                     | 不採用理由                                           |
| --- | ---------------------------------------- | ---------------------------------------------------- |
| A   | Gate 2 正式 PASS まで Prod GO 禁止         | P1 前倒し Prod GO 先例；層 B 4w PASS で十分な根拠    |
| B   | `kl_theta_high=0.05` で保守的に初回投入   | Shadow 正本 0.10/2.0 で 4w PASS；段階下げは rollback 経路 |
| C   | budget_profile に kl キーを追加           | `BUDGET_PROFILE_TOML_KEYS` 外；実験 TOML が正本      |

---

## 4. 本番反映仕様（G2-P3-1 可決時）

### 4.1 変更対象

| ファイル                                                         | 変更内容                                                                 |
| ---------------------------------------------------------------- | ------------------------------------------------------------------------ |
| `artifacts/portfolio_opt/best_portfolio_config.toml`             | `[milp_min_spend_jpy_by_bet_type]` **より前**（ルート）に kl 3 キー追加 |
| 参照用（diff / rollback）                                        | `configs/portfolio/portfolio_prod_kl_overlay.toml`（新規・3 キーのみ）   |

```toml
# P3 Prod GO: signed KL x Zone 6 マス filter（合議 YYYY-MM-DD）
kl_filter_enabled = true
kl_theta_high = 0.10
kl_gamma = 2.0
```

**Shadow 正本と同一**: `configs/portfolio/budget_profile_5000_180000_shadow_kl.toml`

**マージ規則**: `load_params_from_toml(best_portfolio_config.toml)` が予算正本 `budget_profile_5000_180000.toml` とマージ。kl キーは実験 TOML 側のみ（予算正本に同名キーなし）。

### 4.2 可決後手順（運用責任者）

```bash
# 1. 差分確認
diff -u configs/portfolio/portfolio_prod_kl_overlay.toml \
        <(tail -n 5 artifacts/portfolio_opt/best_portfolio_config.toml) || true

# 2. best_portfolio_config.toml へ反映（PR 推奨）
#    portfolio_prod_kl_overlay.toml の 3 行を末尾追記

# 3. 単体確認
uv run pytest tests/unit/analysis/test_signed_kl.py -v
uv run task quality:backend

# 4. API / portfolio キャッシュ無効化（Docker 再起動または invalidate）
#    prediction_service が best_portfolio_config を読む経路を確認

# 5. 証跡起票
# docs/analysis/evidence/doctrine_integration_P3_prod_go_<yyyymmdd>.md

# 6. checklist §2 P3 Prod GO → [x]
```

### 4.3 週次監視（Prod GO 後）

| 指標                    | 閾値 / アクション                                      |
| ----------------------- | ------------------------------------------------------ |
| `n_bets`                | 前週比 −20% 超の連続 2 週 → 合議で rollback 検討       |
| Cell C- skip 過多       | 週次 `signed_kl_distribution` で C- skip が prod 比 2× |
| `roi_proxy_corrected`   | <1.00 が 2 週連続 → runbook §3.6 ロールバック          |
| Gate 2 正式 P3 #1 / #4  | 層 A W1–W4 で事後検証・Brier 再計測                    |

### 4.4 ロールバック（runbook §3.6）

1. **第一段**: `kl_theta_high = 0.05` に下げて 1 週 Shadow 再評価
2. **第二段**: `kl_filter_enabled = false` に戻す（Decision 層 READ のみで signed KL を読む構成）
3. **復帰**: 三者合議のみ（operations-guide §4.3.4）

---

## 5. 層 B エビデンス要約（合議用）

### 5.1 Shadow 4 週（mid w10–w13）

| 週  | prod n_bets | P3 n_bets | Δ   | Cell C- (prod→P3) |
| --- | ----------- | --------- | --- | ----------------- |
| w10 | 62          | 57        | −5  | 6→0               |
| w11 | 75          | 75        | 0   | 0                 |
| w12 | 91          | 84        | −7  | 7→0               |
| w13 | 77          | 75        | −2  | 3→0               |

**合計**: 305 → 291（−14、4.6%）

### 5.2 Gate 2 §3.2.1 P3 行 — 層 B 充足状況

| #   | 条件              | 層 B 状態     | Prod GO 後                         |
| --- | ----------------- | ------------- | ---------------------------------- |
| 1   | Cell A- 事後不的中 | データ不足    | G2-P3-2 waiver → forward 監視      |
| 2   | Cell B+ ROI 改善  | 弱プラス参考  | 週次継続                           |
| 3   | Cell C- 過剰でない | PASS          | 週次継続                           |
| 4   | Zone Brier/ECE    | P2 WF 参考    | G2-P3-3 waiver → forward 監視      |
| 5   | 計算時間 ≤1.3×    | **PASS 1.02×** | 維持                               |

---

## 6. リスク・反論の整理

| 懸念                           | 反論 / 緩和                                                                                    |
| ------------------------------ | ---------------------------------------------------------------------------------------------- |
| Cell A- 事後未検証で本番 ON    | 層 B で A- 専用券 0 件；C- skip で過信馬除外は確認済。forward で A- 再評価                     |
| n_bets −4.6% で機会損失        | Tenet #16 機会損失受容；過剰 skip なし（P3 n_bets ≤ prod 全週）                                |
| Cell B+ ROI 改善が弱い         | filter 主目的は A-/C- skip；B+ boost は副次。平均 delta プラス                                 |
| Gate 2 正式前の本番変更        | P1 ⅛ Kelly と同型の前倒し Prod GO。Gate 2 FULL は層 A 後に別途                                 |
| P5 threshold>0 を誤って同時 ON | G2-P3-4 は「着手判定解禁」のみ。P5 本番 threshold は P5 別合議                                 |

---

## 7. 参加者・配布物

### 7.1 三者合議 — 事前確認

| 役割         | 確認事項                                                                 |
| ------------ | ------------------------------------------------------------------------ |
| 運用責任者   | Docker API 再起動・週次 `mvp_weekly` 監視・rollback PR 経路              |
| モデル責任者 | shadow_4w / supplement 数値・kl マージ規則・Gate 2 残条件 waiver 妥当性 |
| 思想責任者   | Vol.II §03 signed KL 6 マス思想と skip/boost 方向の整合                  |

### 7.2 添付資料

| #   | 資料              | パス                                                                                      |
| --- | ----------------- | ----------------------------------------------------------------------------------------- |
| 1   | 本パック          | 本ファイル                                                                                |
| 2   | P3 Merge GO       | [P3_merge_go](./doctrine_integration_P3_merge_go_20260525.md)                           |
| 3   | Shadow 4w         | [P3_shadow_4w](./doctrine_integration_P3_shadow_4w_20260527.md)                         |
| 4   | 層 B 補完         | [P3_layer_b_supplement](./doctrine_integration_gate2_p3_layer_b_supplement_20260527.md)   |
| 5   | Gate 2 rehearsal  | [gate2_rehearsal](./doctrine_integration_gate2_rehearsal_20260527.md)                   |
| 6   | Gate 2 正式準備   | [gate2_formal_prep](./doctrine_integration_gate2_formal_prep_20260527.md)               |
| 7   | Shadow kl TOML    | `configs/portfolio/budget_profile_5000_180000_shadow_kl.toml`                             |
| 8   | Prod overlay 参照 | `configs/portfolio/portfolio_prod_kl_overlay.toml`                                        |
| 9   | ロールバック      | runbook §3.6、`docs/guide/operations-guide.md` §4.3                                       |
| 10  | checklist §2 P3   | [doctrine-integration-checklist.md](../../../work/plan/doctrine-integration-checklist.md) |

---

## 8. 合議後タスク（チェックリスト連動）

| 決議              | 更新先                                                                                       |
| ----------------- | -------------------------------------------------------------------------------------------- |
| G2-P3-1 可決      | `best_portfolio_config.toml` 反映、§4.17g、§2 P3 Prod GO `[x]`、P3 prod go evidence 起票     |
| G2-P3-2/3 可決    | §3.2.1 P3 #1/#4 waiver 注記、gate2 formal prep 部分合議節                                    |
| G2-P3-4 可決      | §2 P5/P8/P11 着手判定合議をスケジュール可能に                                                 |
| G2-FULL 延期      | 変更なし（層 A forward 待ち）                                                                |

**議事録**: [doctrine_integration_gate2_p3_council_minutes_20260527.md](./doctrine_integration_gate2_p3_council_minutes_20260527.md)  
**決議票**: [doctrine_integration_gate2_p3_council_ballot_20260527.md](./doctrine_integration_gate2_p3_council_ballot_20260527.md)

---

## 9. 関連コマンド（当日デモ用）

```bash
uv run pytest tests/unit/analysis/test_signed_kl.py -v
uv run task analysis:probe-doctrine-forward-weeks
bash scripts/run_doctrine_gate2_rehearsal.sh 20260527 mid
uv run python scripts/analyze_gate2_p3_layer_b_supplement.py
uv run task quality:backend
```
