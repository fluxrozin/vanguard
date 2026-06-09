# 戦術プリセット v2 OOF BT 証跡 (Phase 2b–2c)

Status: **条件付き GO（staging）**（2026-05-30）

正本: [`docs/history/plans/tactic-preset/tactic-preset-redesign-design.md`](../../history/plans/tactic-preset/tactic-preset-redesign-design.md) §6.1–6.3

## 1. 実行条件

| 項目                         | 値                                                                             |
| ---------------------------- | ------------------------------------------------------------------------------ |
| コマンド                     | `uv run task analysis:build-preset-backtest-milp`                              |
| artifact                     | `artifacts/monitoring/preset_backtest_milp.json`                               |
| 退避                         | `preset_backtest_milp_phase2_pre2b.json` · `preset_backtest_milp_phase2b.json` |
| legacy                       | `preset_backtest_milp_legacy_all_milp.json`                                    |
| `VANGUARD_TACTIC_PROFILE_V2` | **1** (config 既定 ON)                                                         |
| Phase 2b                     | D15 min_profit=0 · D16 Kelly クランプ + gate-aware 貪欲                        |
| Phase 2c                     | D17 保守 slot/max_single/min_eri · 分散 show adopt + penalty 0.35              |
| 生成日時                     | 2026-05-29T18:03:43Z                                                           |

## 2. サマリ (v2 vs legacy)

| preset       | legacy n_bets | v2 n_bets | legacy hit_rate | v2 hit_rate | legacy ROI | v2 ROI |
| ------------ | ------------: | --------: | --------------: | ----------: | ---------: | -----: |
| standard     |          5393 |      5393 |           0.035 |       0.035 |       0.82 |   0.82 |
| conservative |           293 |  **3580** |           0.024 |       0.115 |       1.18 |   0.69 |
| diversified  |          1218 |  **6112** |           0.029 |       0.098 |       0.70 |   0.76 |
| aggressive   |          4921 |      4658 |           0.039 |       0.067 |       0.86 |   0.80 |

## 3. §6.1 構造指標（Phase 2c・BET レースのみ）

| 指標            |      保守 |     分散 |     積極 | 期待順序            | 判定     |
| --------------- | --------: | -------: | -------: | ------------------- | -------- |
| BET レース数    |      3580 |     3056 |     2999 | ≥500                | **PASS** |
| 平均点数        |      1.00 | **2.00** |     1.55 | 分散 > 積極 ≥ 保守  | **PASS** |
| 1 点中央値 (円) |       700 |      800 | **2200** | 保守 > 積極 >> 分散 | **未達** |
| 券種 HHI        |      1.00 |     1.00 | **0.86** | 分散 < 保守 < 積極  | **未達** |
| 平均異馬数      |      2.00 | **3.65** |     2.01 | 分散 > 積極 ≥ 保守  | **PASS** |
| 券 hit_rate     | **0.115** |    0.098 |    0.067 | 分散 > 保守 > 積極  | **未達** |

**§6.1**: **3/6 PASS**（Phase 2c チューニングでも 3 指標は OOF 構造上変わらず）

未達の構造理由:

- **1 点中央値**: 積極 B_disp=5000×0.5 cap vs 保守 B_disp=3000×0.42。Kelly 提案が show 700 円級で moderate でも引上げ不足。
- **HHI**: OOF executable の 96% が wide-only レース。2 点 wide でも HHI=1.0。
- **hit_rate**: 保守 show 中心が分散 wide より券 hit_rate 高い。

## 4. §6.3 GO 基準

| 基準                      | 結果                       |
| ------------------------- | -------------------------- |
| AC-01〜07 単体            | **PASS**                   |
| §6.1 順序                 | **部分達 3/6**             |
| 分散 n_bets ≥ 標準比 −30% | **PASS**（6112/5393=113%） |
| NO_GO: 分散 1点 > 積極    | **PASS**                   |
| NO*GO: w*\* cap           | **PASS**                   |

### legacy diversify 比

| 項目         | legacy |     v2 |
| ------------ | -----: | -----: |
| n_bets       |   1218 |   6112 |
| ROI          |   0.70 |   0.76 |
| max_drawdown |  −6.28 | −11.91 |

NO_BET は **低下**。DD は legacy 比悪化（許容 +10% 超）— BET 増に伴う exposure 増。

## 5. Gate 2 判定

**条件付き GO（staging）**

- 層 O パイプライン・n_bets 正常化・AC 単体は達成
- §6.1 3 指標・DD 許容は **本番 monitoring / 次四半期合議** に持ち越し
- `VANGUARD_TACTIC_PROFILE_V2` 既定 ON のまま staging 観察可（plan §7 ロールバック手順）

## 6. Phase 履歴

| Phase    | conservative n_bets | diversified n_bets |
| -------- | ------------------: | -----------------: |
| 2 (初回) |                   0 |                 10 |
| 2b       |                3580 |               6124 |
| 2c       |                3580 |               6112 |

## 7. 合議・実装決定

| ID      | 内容                                          |
| ------- | --------------------------------------------- |
| D13–D14 | ticket_slot=200 維持 · max_share cap 意図的   |
| D15–D16 | min_profit=0 · Kelly クランプ + gate-aware    |
| D17     | Phase 2c チューニング（§6.1 残差は OOF 構造） |

## 8. 関連

- 計画: [`tactic-preset-redesign-plan.md`](../../history/plans/tactic-preset/tactic-preset-redesign-plan.md)
- Frontend: `ProRaceTacticField` ツールチップ（分散=多点数・小額・券種 cap）
- spec: `docs/spec/optimization-design.md` §10.7 · `webui-guide.md` §9.4.5
