# Doctrine Integration Gate 1 — 合議準備パック — 2026-05-25

## 1. 目的と位置づけ

| 項目   | 内容                                                                                                                                  |
| ------ | ------------------------------------------------------------------------------------------------------------------------------------- |
| 対象   | 加速トラック **Gate 1 前**の三者合議（2 セッションに分割可能）                                                                        |
| 判定者 | 運用責任者 + モデル責任者 + 思想責任者                                                                                                |
| 正本   | Plan §4.7.6・§7.5、checklist §0・§3.1、runbook §0.8–§0.9                                                                              |
| 本書   | **合議前配布用**。決議は [議事録テンプレート](./doctrine_integration_gate1_council_ballot_20260525.md) に記録し、checklist を更新する |

**既完了の合議**: §10 第 1 回合議（2026-05-25）— [brief](./doctrine_integration_s10_council_brief_20260525.md) / [議事録](./doctrine_integration_s10_council_minutes_20260525.md)

---

## 2. 合議セッション構成（推奨）

| セッション          | タイミング                          | 所要  | 主決議                                     |
| ------------------- | ----------------------------------- | ----- | ------------------------------------------ |
| **A — 前倒し運用**  | **今週**（層 A データ到達前でも可） | 45 分 | 層 A 2 週短縮の有効化、⅛ Kelly Prod GO     |
| **B — Gate 1 正式** | **A5**（層 A 連続2週 PASS 後）      | 60 分 | Gate 1 通過 / 不通過、¼ Kelly フル移行可否 |

セッション A を先に可決しない場合、⅛ Kelly 本番切替と forward 2 週判定は **実施不可**（Plan §4.7.6）。

---

## 3. セッション A — 前倒し運用（アジェンダ）

### 3.1 事前配布（全員・合議 24h 前）

| #   | 資料              | パス                                                                                                                                                                                    |
| --- | ----------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1   | 本パック          | 本ファイル                                                                                                                                                                              |
| 2   | 層 B 3 ストラタ   | [gate1_rehearsal_20260525.md](./doctrine_integration_gate1_rehearsal_20260525.md)                                                                                                       |
| 3   | P1 中期4週 Shadow | [P1_mid4_shadow_merge_go](./doctrine_integration_P1_mid4_shadow_merge_go_20260525.md) / [merge_go_batch.json](../../artifacts/monitoring/doctrine_layer_a/merge_go_batch_20260525.json) |
| 4   | P4 運用方針       | [P4_policy_council](./doctrine_integration_P4_policy_council_20260525.md)                                                                                                               |
| 5   | ⅛ Kelly 候補 TOML | `configs/portfolio/budget_profile_5000_180000_eighth_kelly.toml`                                                                                                                        |
| 6   | ロールバック手順  | `docs/guide/operations-guide.md` §4.3、`runbook` §1.7                                                                                                                                   |
| 7   | 層 A 週マップ     | [W1_week_map](./doctrine_integration_W1_week_map_20260525.md)                                                                                                                           |

### 3.2 決議事項一覧

| ID        | 論点                                                                               | 推奨案     | 根拠                                                                                                 |
| --------- | ---------------------------------------------------------------------------------- | ---------- | ---------------------------------------------------------------------------------------------------- |
| **G1-A1** | 加速トラックで Gate 1–3 の層 A forward を **4 週 → 2 週**に短縮する                | **可決**   | §4.7.6 条件 1〜4 の自己評価（下表）                                                                  |
| **G1-A2** | P1 **⅛ Kelly** を本番 `budget_profile_5000_180000.toml` に反映する（Prod GO）      | **可決**   | 層 B 中期 w10–w13 Shadow 4/4 PASS；rollback 手順正本化済み                                           |
| **G1-A3** | P4 Soft を Gate 1 の「penalty 本番採用」前提としない                               | **可決**   | Soft Optuna best α=0.0；[P4_policy](./doctrine_integration_P4_policy_council_20260525.md) 決議と整合 |
| **G1-A4** | P13 `doctrine_alignment` の加速要件（層 B 2週 + 層 A 1週）を Gate 1 通過条件とする | **可決**   | 数値ゲートは緩めない。出力スキーマのみ層 B で先行確認可                                              |
| **G1-A5** | `zone_share_within_anchor=false` を Gate 1 **不通過理由に含めない**（観測期）      | **再確認** | §10 #2・operations-guide §4.3.2 で確定済み                                                           |

### 3.3 Plan §4.7.6 — 層 A 2 週短縮の条件チェック（合議用）

| #   | 条件                                                  | 状態 | 証跡                                                                                             |
| --- | ----------------------------------------------------- | ---- | ------------------------------------------------------------------------------------------------ |
| 1   | 層 B 中期（w10–w13）採用ゲート相当が **連続4週 PASS** | ✅   | [P1 mid4](./doctrine_integration_P1_mid4_shadow_merge_go_20260525.md)                            |
| 2   | 層 B **早期・後期**で装置・リグレッション 0 が PASS   | ✅   | [gate1_rehearsal](./doctrine_integration_gate1_rehearsal_20260525.md) early/mid/late すべて PASS |
| 3   | 層 A は新週到達後 **連続2週**で同条件（数値緩和なし） | ⏳   | W1=2026w23 週次未実行（予測 CSV 待ち）                                                           |
| 4   | Gate evidence で **層 B 表と層 A 表を別節**記載       | 📋   | 本合議でテンプレート採用（下記 §5）                                                              |

**合議メモ**: 条件 3 はセッション A 可決後も **未達のまま Gate 1 正式（セッション B）は不可**。短縮ルールの有効化と、forward 週の PASS は別である。

### 3.4 G1-A2 実施手順（可決後・運用責任者）

```bash
# 1. 差分確認（fixed → ⅛ Kelly）
diff -u configs/portfolio/budget_profile_5000_180000.toml \
        configs/portfolio/budget_profile_5000_180000_eighth_kelly.toml

# 2. 本番正本へ反映（PR 推奨）
cp configs/portfolio/budget_profile_5000_180000_eighth_kelly.toml \
   configs/portfolio/budget_profile_5000_180000.toml

# 3. 証跡起票
# docs/analysis/evidence/doctrine_integration_P1_prod_go_<yyyymmdd>.md

# 4. checklist §5.10 の Phase 1.B を [x]
```

**ロールバック**: ROI < 1.00 が 2 週連続 → `staking_mode=fixed` へ戻す（runbook §1.7）。合議なしの個人復帰は禁止（§4.3.4）。

### 3.5 リスク・反論の整理

| 懸念                     | 反論 / 緩和                                                                                                  |
| ------------------------ | ------------------------------------------------------------------------------------------------------------ |
| ⅛ Kelly で DD 悪化       | 層 B では prod/shadow 同一候補；本番は `kelly_max_bet_per_ticket` 等の上限は維持。週次で `max_drawdown` 監視 |
| 2 週では統計不足         | 採用ゲート数値は **週あたり**閾値を維持。2 週は「連続 PASS の本数」だけ短縮                                  |
| P4 Soft 未達で Gate 不能 | α=0.0 固定は **意図的見送り**。Gate 1 では「実装＋Optuna 完走＋採用見送り」で足りる（P4 policy）             |
| 層 A 未開始で前倒し合議  | 短縮 **ルール**と **Prod GO** の承認のみ。正式 Gate は層 A 2 週後                                            |

---

## 4. セッション B — Gate 1 正式（アジェンダ・事前準備）

### 4.1 実施条件（すべて ✅ になるまで開催しない）

| 項目            | 必要値                     | 現状（2026-05-25）                                                      |
| --------------- | -------------------------- | ----------------------------------------------------------------------- |
| セッション A    | G1-A1〜A5 可決             | ⏳ 未開催                                                               |
| 層 A forward    | **連続2週**採用ゲート PASS | 0/2（[forward 進捗](./doctrine_integration_gate1_forward_20260525.md)） |
| P1 ⅛ Kelly 本番 | Prod GO 反映済み           | ⏳ セッション A 待ち                                                    |
| P13 alignment   | 加速: B 2週 + A 1週 出力   | ⏳                                                                      |
| P4              | 実装＋Soft 見送り記録      | ✅ オフライン完走                                                       |

### 4.2 通過条件チェックリスト（§3.1.1 写し）

| Phase | 条件                                                   | 層 B           | 層 A           |
| ----- | ------------------------------------------------------ | -------------- | -------------- |
| P1    | ⅛ Kelly 後 採用ゲート（roi≥1.0, dd≥-0.20, n_bets≥150） | ✅ mid4 Shadow | ⏳ 2週         |
| P7    | auto-halt 4 トリガ                                     | ✅             | 週次で継続確認 |
| P2    | zone_filter=False・Brier 不変                          | ✅             | 観測継続       |
| P4    | Soft ±2% または見送り                                  | ✅ 見送り      | 記録のみ       |
| P13   | doctrine_alignment 連続出力                            | ⏳ replay 2週  | ⏳ 1週         |

### 4.3 可決時のアクション

1. `docs/analysis/evidence/doctrine_integration_gate1_<yyyymmdd>.md` を起票（§5 テンプレート）
2. checklist §3.1.2 に判定日・署名・「通過」
3. **¼ Kelly フル**（`kelly_fraction=0.25`）移行 PR を A5 週内に起票（Plan §5.1.2 Phase 1.C）

### 4.4 否決時のアクション

1. `doctrine_integration_gate1_fail_<yyyymmdd>.md` 起票
2. runbook §1.7 ロールバック（`fixed` 維持 / ⅛ Kelly 撤回）
3. 3 Gate 連続不通過に近づく場合は §10 #9 に従いロードマップ中止を検討

---

## 5. Gate 1 正式 evidence テンプレート（層 B / A 分離）

セッション B 可決時に `doctrine_integration_gate1_<yyyymmdd>.md` へコピーする。

```markdown
# Doctrine Integration Gate 1 — 正式判定 — YYYY-MM-DD

## 判定

- 結果: 通過 / 不通過
- 判定者: 運用 / モデル / 思想（署名）

## §B 層 B（リハーサル・replay）

| ストラタ | 週      | 採用ゲート | P1 shadow | P13 alignment | 備考 |
| -------- | ------- | ---------- | --------- | ------------- | ---- |
| mid      | w10–w13 | …          | …         | …             | …    |

## §A 層 A（forward 正式）

| Doctrine 週 | ISO 週  | 採用ゲート | P1（⅛ Kelly 後） | P13 | zone_share（観測） |
| ----------- | ------- | ---------- | ---------------- | --- | ------------------ |
| W1          | 2026w23 | …          | …                | …   | …                  |
| W2          | 2026w24 | …          | …                | …   | …                  |

## P4 扱い

- Soft Optuna 完走・本番 α=0.0 固定・penalty 採用見送り（合議 YYYY-MM-DD）

## 付議

- ¼ Kelly フル移行 PR: 起票 / 見送り
```

---

## 6. 役割別事前確認（合議当日朝）

### 運用責任者

- [ ] `run_doctrine_layer_a_weekly.sh` の実行権限・DB 接続
- [ ] ⅛ Kelly 切替後の週次監視（`mvp_weekly`・auto-halt）手順
- [ ] ロールバック PR の起票経路

### モデル責任者

- [ ] merge_go_batch / gate1_rehearsal の数値に異論がないか
- [ ] P4 α=0.0 固定が Gate 1 解釈と矛盾しないか
- [ ] 層 A 2 週で n_bets≥150 が現実的か（週次ボリューム）

### 思想責任者

- [ ] Tenet iii（σ 管理）と ⅛ Kelly 段階移行の整合
- [ ] 2 週短縮が「質・量・時間」3 制約を毀損しないか（checklist §2.1）
- [ ] 不通過時の撤退が §9 思想ロールバックと一致するか

---

## 7. 合議後タスク（チェックリスト連動）

| 決議              | checklist 更新                                           |
| ----------------- | -------------------------------------------------------- |
| G1-A1 可決        | §0「層 A 2週短縮」→ `[x]`                                |
| G1-A2 可決        | §5.10 Phase 1.B → `[x]`、P1 Prod GO evidence 起票        |
| G1-A3 可決        | §3.1.1 P4 → 「見送りで足りる」注記 + `[x]`（合議日記入） |
| セッション B 通過 | §3.1.2 全行、`doctrine_integration_gate1_<date>.md`      |

**議事録**: [doctrine_integration_gate1_council_ballot_20260525.md](./doctrine_integration_gate1_council_ballot_20260525.md)

---

## 8. 関連コマンド（当日デモ用）

```bash
uv run task analysis:check-doctrine-w1-preflight
uv run task analysis:check-doctrine-gate1-forward
uv run task analysis:export-doctrine-gate1-forward-evidence
uv run task analysis:run-doctrine-merge-go-batch
```
