# Stage1 deploy PG-6 合議議事録 — U4 shadow pilot（Tier C）

## 要点

- **日付**: 2026-06-15
- **判定**: **可決** — 標準 · 利益最大を **Tier C shadow pilot** とする。本番 TOML 自動反映 **禁止**。
- **合議者**: 開発担当（是正レーン PG-6 · ユーザー指示「順番にすべて完了」）

| 票番    | 決定                                             | 状態    |
| ------- | ------------------------------------------------ | ------- |
| Q-PG6-1 | 標準 PG-9 **#7** shadow pilot                    | ✅ 可決 |
| Q-PG6-2 | 利益最大 joint **#24** focus ゲート shadow pilot | ✅ 可決 |
| Q-PG6-3 | 別券種 PG-7 **#17** 参照維持 · gate #64 不採用   | ✅ 可決 |
| Q-PG6-4 | shadow manifest 正本化 + export task             | ✅ 可決 |
| Q-PG6-5 | **continue_review** 維持 · Tier C 例外可         | ✅ 可決 |

---

## 1. 可決理由

1. FPA014 · FPA013b 監査が完走し、Tier C 候補の数値根拠が JSON · review に固定されている。
2. 探索レーン（PG-9 80 trial hard · joint #24）で **標準 G-ROI · 利益最大 G-ROI/G-BAND** が部分達成された。
3. 計画 §0.6 どおり **部分達成でも合議可決すれば pilot 検討可** — 自動却下しない。
4. 本番反映は手動 · 合議のみ — **自動配線禁止** を維持する。

---

## 2. shadow 条件

| 条件      | 内容                                                                                      |
| --------- | ----------------------------------------------------------------------------------------- |
| 対象      | 標準 · 利益最大のみ pilot · 別券種は参照                                                  |
| 正本      | `artifacts/monitoring/stage1_deploy_remediation/stage1_deploy_shadow_pilot_manifest.json` |
| 監査再現  | FPA014 · FPA013b コマンド（manifest `reproduction` 節）                                   |
| 本番 TOML | **触らない**                                                                              |
| 解除条件  | Tier S/A または pilot 期間後の再合議                                                      |

---

## 3. 次アクション（合議確定）

| 順  | タスク                                                   | 状態                                                                                                                             |
| --- | -------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------- |
| 1   | `analysis:export-stage1-deploy-shadow-pilot-config` 実行 | 合議直後                                                                                                                         |
| 2   | PG-7 hard G-CORR **#45** 全窓評価                        | 合議直後                                                                                                                         |
| 3   | execution-backlog · 是正計画 · PG-6 採用提案 同期        | 合議直後                                                                                                                         |
| 4   | pilot 初回観測 evidence（round 1）                       | ✅ **2026-06-15** — [`stage1_deploy_shadow_pilot_observation_20260615.md`](./stage1_deploy_shadow_pilot_observation_20260615.md) |

---

## 4. 参照

- パック: [`stage1_deploy_pg6_council_pack_20260615.md`](./stage1_deploy_pg6_council_pack_20260615.md)
- 採用提案: [`stage1_deploy_pg6_adoption_proposal_20260615.md`](./stage1_deploy_pg6_adoption_proposal_20260615.md)
