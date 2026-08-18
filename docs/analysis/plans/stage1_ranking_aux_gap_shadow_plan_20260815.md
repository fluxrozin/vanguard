# Stage1 ranking_aux 影再学習 — 予測差改善 — 計画 — 2026-08-15

Status: **closed · No-Go（2026-08-15）**  
Related: [`stage1_gap_model_body_scrutiny_20260815.md`](../evidence/stage1_gap_model_body_scrutiny_20260815.md) · [`weekly_gap_layer_shadow_diag_20260815.md`](../evidence/weekly_gap_layer_shadow_diag_20260815.md) · 結果 [`stage1_ranking_aux_gap_shadow_20260815.md`](../evidence/stage1_ranking_aux_gap_shadow_20260815.md)

**本番 TOML 自動反映禁止** · **本番 `artifacts/models` 上書き禁止**（影ディレクトリのみ）。

---

## 要点

- **この文書の目的**: 同じ 70 特徴で順位補助を作り直し、予測差が広がるか影で確かめる手順である。
- **読者が取る判断**: 承認後に影実験を回す。伸びなければ閉じる。
- **いま関係あること**: 本番の順位補助は列不一致で死んでいる。閾値緩和はしない。

---

## 1. 背景

影診断 A では eval_lomo でも閾値通過 ≈33%。案C精査で、本番 `ranking_aux` は **70 列分類 vs 61 列 ranker** で無効と確定した。

仮説: 同一特徴の LambdaRank を `(1-w)*分類 + w*レース内softmax(rank)` で混ぜると、1位−2位差が広がる。

---

## 2. スコープ

| 含む                                                    | 含まない                         |
| ------------------------------------------------------- | -------------------------------- |
| 影出力先への ranking_aux 再学習                         | 本番 models / TOML / `.env` 変更 |
| w30–32（216R）の gap 再計測（A と同窓）                 | 閾値 `min_confidence_gap` 変更   |
| weight はまず学習正本候補の小集合（例 0.10 / 0.15）     | 全期間 WF 拡張 · Optuna 大規模   |
| 校正は既存 eval_lomo 成果物を **読み取り専用** で併用可 | AUD-26 本番戦術変更              |

---

## 3. ワークパッケージ

| ID       | 内容                                                                                    | Done                          |
| -------- | --------------------------------------------------------------------------------------- | ----------------------------- |
| **RA-0** | 本計画の承認（本番非反映を明示）                                                        | 運用者 OK                     |
| **RA-1** | L4-WF 正本 TOML を派生し `ranking_aux_mode=blend` · 同一 70 列 · **出力を影 root のみ** | 影に ranker + aux JSON        |
| **RA-2** | 影エンジン（または一時 models symlink）で w30–32 gap を計測                             | JSON: P50 · 通過率 · gap=0 率 |
| **RA-3** | A の eval 行と比較し Go/No-Go                                                           | evidence 1 枚                 |
| **RA-4** | No-Go なら close · Go なら執行影+合議パック                                             | backlog 更新                  |

---

## 4. KPI（Go 条件 · 仮）

ベースライン（A · eval_lomo · 216R）:

| 指標             | ベース |                 Go 目安 |
| ---------------- | -----: | ----------------------: |
| gap P50          | ≈0.061 |               **≥0.08** |
| 閾値≈0.10 通過率 | ≈0.329 |               **≥0.50** |
| gap=0 率         |    0.0 | **悪化しない**（≤0.02） |

いずれか一方の Go 目安達成 + gap=0 非悪化で **条件付き Go**（執行 ROI 影が次段必須）。  
両方未達なら **No-Go · C1 close**。

---

## 5. リスクとチェック

| リスク                  | 緩和                                               |
| ----------------------- | -------------------------------------------------- |
| 本番 models 上書き      | 影 root のみ · 書込先をスクリプト引数で固定        |
| 校正と blend 入力のずれ | 影では raw→blend→eval_lomo の順をログに残す        |
| AUD-26 交絡             | 本番差替前に観察窓への影響を合議で明示             |
| 長時間 WF               | 承認後のみ。スモーク期間を先に切る案を RA-1 で提示 |

---

## 6. 再現（承認後）

```text
# 例（実装後に task 名を確定）
uv run task analysis:stage1-ranking-aux-gap-shadow -- --out-root artifacts/monitoring/stage1_ranking_aux_gap_shadow_20260815
```

比較窓: 2026w30–w32 · 閾値は本番 `min_confidence_gap` 参照のみ。

---

## 7. 更新履歴

| 日付       | 内容                           |
| ---------- | ------------------------------ |
| 2026-08-15 | 初版 draft（実行は承認待ち）   |
| 2026-08-15 | 実行 · w015 No-Go · 計画 close |
