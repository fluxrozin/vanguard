# Stage1 deploy shadow pilot — 観測記録 round 2 — 2026-06-15

- generated_at: `2026-06-15T04:38:41+00:00`
- observation_round: **2**
- 親 manifest: [`stage1_deploy_shadow_pilot_manifest.json`](../../artifacts/monitoring/stage1_deploy_remediation/stage1_deploy_shadow_pilot_manifest.json)
- 前回: [`stage1_deploy_shadow_pilot_observation_20260615.md`](./stage1_deploy_shadow_pilot_observation_20260615.md)（round 1）
- 合議: [`stage1_deploy_pg6_council_minutes_20260615.md`](./stage1_deploy_pg6_council_minutes_20260615.md)

## 要点

- **目的**: Tier C shadow pilot の数値が、監査時（FPA014 / FPA013b）と再び一致するか確認する。
- **結論**: **CONTINUE_OBSERVATION** — 標準 · 利益最大とも **±0.5pp 以内（実質 0.0pp）**。
- **本番 TOML 変更**: **なし**

---

## 1. 実行内容

| 項目            | コマンド / 正本                                                                                                                                |
| --------------- | ---------------------------------------------------------------------------------------------------------------------------------------------- |
| 標準 pilot 再現 | `uv run task analysis:fpa014-deploy-pg9-standard-redesign-audit -- --skip-audit`                                                               |
| 利益最大 再現   | `uv run task analysis:fpa013-deploy-combined-remediation-audit -- --gate-source joint --joint-gates-trial 24 --pg7-gate-trial 64 --skip-audit` |
| 正本 JSON       | `artifacts/monitoring/stage1_deploy_remediation/stage1_deploy_shadow_pilot_observation_20260615_round2.json`                                   |

---

## 2. 標準（PG-9 trial #7）再現

| 指標            | FPA014 参照 |    round 2 |      差分 |
| --------------- | ----------: | ---------: | --------: |
| 全体回収率(ROI) |  **101.9%** | **101.9%** | **0.0pp** |
| 参戦率(PR)      |   **12.9%** |  **12.9%** | **0.0pp** |
| 2025通年 ROI    |  **104.1%** | **104.1%** | **0.0pp** |
| 2026 YTD ROI    |   **98.2%** |  **98.2%** | **0.0pp** |

**判定: PASS** — 参照 ±0.5pp 以内 · 購入 CSV キャッシュ hit。

---

## 3. 利益最大（joint #24 focus ゲート）再現

| 指標            | FPA013b 参照 |    round 2 |      差分 |
| --------------- | -----------: | ---------: | --------: |
| 全体回収率(ROI) |   **101.6%** | **101.6%** | **0.0pp** |
| 参戦率(PR)      |    **31.4%** |  **31.4%** | **0.0pp** |
| 2025通年 ROI    |   **102.6%** | **102.6%** | **0.0pp** |
| 2026 YTD ROI    |    **99.9%** |  **99.9%** | **0.0pp** |

**判定: PASS** — 参照 ±0.5pp 以内 · 購入 CSV キャッシュ hit。

---

## 4. 観察所見

| 項目      | 状態                                             |
| --------- | ------------------------------------------------ |
| 再現性    | **PASS** — round 1 と同様 · 数値完全一致         |
| Tier      | **C** 維持 · **continue_review** 維持            |
| G-YEAR    | 標準 2025 通年は監査時どおり **未達** — 悪化なし |
| 本番 TOML | **変更なし**                                     |

---

## 5. 総合判定

| 項目      | 判定                                          |
| --------- | --------------------------------------------- |
| 再現性    | **PASS**                                      |
| **推奨**  | **CONTINUE_OBSERVATION**（shadow pilot のみ） |
| 本番 TOML | **変更なし**                                  |
| 次回      | **月次目安** または pilot 期間後の再合議      |

---

JSON 正本: `artifacts/monitoring/stage1_deploy_remediation/stage1_deploy_shadow_pilot_observation_20260615_round2.json`
