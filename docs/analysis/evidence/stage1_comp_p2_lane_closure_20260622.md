# COMP-P2 レーン完走 — 別券種 ③ 独立探索 — 2026-06-22

## 要点

- **この文書の目的**: COMP-P1 フォロー **AT-03 ③ 独立** レーン（DEF-03-A〜G）の **WP-0〜5** を横断で閉じる。
- **読者が取る判断**: status = **comp_p2_lane_closed** · 別券種 UI **差替見送り** · 本番 **3 枠維持**。
- **本番 TOML 変更**: **なし**

---

## 1. 入力 evidence

| 根拠                                                                                                        | 内容                                      |
| ----------------------------------------------------------------------------------------------------------- | ----------------------------------------- |
| [COMP-P1 合議](./stage1_comp_p1_council_minutes_20260621.md)                                                | 生存 0 · Q-CP1-8 で COMP-P2 起票可決      |
| [COMP-P2 plan](../plans/stage1_comp_p2_at03_layer3_independent_plan_20260621.md)                            | DEF-03-A〜G · 生存ゲート正本              |
| [COMP-P2 合議](./stage1_comp_p2_council_minutes_20260622.md)                                                | 別券種差替見送り · 3 枠維持               |
| [survival JSON](../../artifacts/monitoring/comp_p2/comp_p2_def03_survival_screen.json)                      | 生存 **0** / 7 ③                          |
| [adoption JSON](../../artifacts/monitoring/comp_p2/comp_p2_def03_adoption_proposal.json)                    | 代表 **0** · `defensive_replacement_none` |
| [Optuna summary](../../artifacts/monitoring/comp_p2/comp_p2_def03_optuna/comp_p2_def03_optuna_summary.json) | 40 trial × 7 ③ · 候補窓最良               |

---

## 2. 機械判定サマリ

| 項目                    | 結果                                                        |
| ----------------------- | ----------------------------------------------------------- |
| Optuna                  | **7/7** ③ · 40 trial 完走                                   |
| 生存 trial              | **0** — 全ゲート + ホールドアウト同時通過なし               |
| 別券種代表              | **0** — WP-3 `n_adopt=0`                                    |
| G-SURV-5 単独通過       | B · C · F · G（いずれも他ゲートまたはホールドアウトで脱落） |
| ホールドアウト ROI≥130% | **DEF-03-G のみ**（136.6%）— 採用には至らず                 |

### 2.1 独立化の示唆（記録のみ · 次レーン候補）

| ③   | vs 標準 Jaccard | 備考                                          |
| --- | --------------- | --------------------------------------------- |
| F   | 0.25            | 参戦帯 · 点数 · 月次相関 · ホールドアウト未達 |
| G   | 0.35            | ホールドアウト通過 · 参戦帯 · 月次相関が壁    |

**A/D/E 同型**: ② PG-8 light が ③ を上書きし COMP-P1 AT-03 と同一買い目に収束した疑い — 将来 plan では ②/③ 分離を要検討。

---

## 3. 完了チェック（plan §8）

| #   | 条件                                          | 判定                          |
| --- | --------------------------------------------- | ----------------------------- |
| 1   | WP-0 manifest · Doctrine ②③ 突合              | ✅                            |
| 2   | DEF-03-A〜G Optuna + 生存スクリーン完走       | ✅                            |
| 3   | ホールドアウト通過代表 **0** を evidence 明示 | ✅                            |
| 4   | vs 標準 Jaccard · utility 表                  | ✅（合議 §2 · survival JSON） |
| 5   | WP-5 合議で別券種差替可否可決                 | ✅                            |
| 6   | posture · backlog 同期                        | ✅                            |

---

## 4. クローズ後の扱い

| 項目           | 状態                                                                        |
| -------------- | --------------------------------------------------------------------------- |
| COMP-P2 レーン | **closed**（本 doc · [合議](./stage1_comp_p2_council_minutes_20260622.md)） |
| 本番 3 枠      | **維持** — 標準 / 利益最大 / 別券種 · 旧 defensive 実装継続                 |
| WP-4 review    | **省略** — 生存 0                                                           |
| WP-6 UI PR     | **起票しない** — Q-CP2-6 否決                                               |
| 追加 ③ 探索    | **起票しない** — Q-CP2-8 否決（示唆は §2.1 に記録のみ）                     |
| 本番 TOML      | **自動反映禁止** 継続                                                       |

---

## 5. 再現コマンド（監査用）

```bash
uv run task analysis:stage1-comp-p2-def03-manifest
uv run task analysis:stage1-comp-p2-def03-shadow-optuna
uv run task analysis:stage1-comp-p2-def03-survival-screen
uv run task analysis:stage1-comp-p2-def03-adoption-proposal
```

---

## 6. 更新履歴

| 日付       | 内容                                               |
| ---------- | -------------------------------------------------- |
| 2026-06-22 | 初版 — WP-0〜5 完走 · 生存 0 · comp_p2_lane_closed |
