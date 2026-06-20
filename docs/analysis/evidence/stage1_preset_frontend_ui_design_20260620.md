# preset 試験スロット — Frontend UI 設計 — 2026-06-20

Status: **closed** — Phase 1/2 完走 — [P3 closure](./stage1_preset_p3_lane_closure_20260620.md)

## 要点

- **この文書の目的**: 本番 3 枠に加え、試験用プリセット（堅実 · 参戦 L4）を PRO 1 レース UI に **開発のみ** 表示する設計を固定する。
- **読者が取る判断**: **Phase 1 = 表示のみ**（試験枠は無効 · API 未配線）。予測 API 拡張は別バッチ。
- **いま関係あること**:
  - 本番 UI は **3 択**（標準(堅実) / 利益最大 / 別券種）のまま
  - `NEXT_PUBLIC_TRIAL_PRESET_UI=1` で **+2 試験ボタン**を表示（選択不可 · 「試験」バッジ）
  - 正本ラベル · 参考帯は `PRESET_UI_LABELS` / `PRESET_PR_REFERENCE_BANDS` と一致

---

## 1. 背景

| 経緯          | 内容                                                                                                                |
| ------------- | ------------------------------------------------------------------------------------------------------------------- |
| P2 完走       | [`stage1_preset_p2_lane_closure_20260620.md`](./stage1_preset_p2_lane_closure_20260620.md) — manifest 登録済み      |
| P3 R1–R5 完走 | [`stage1_preset_trial_observation_20260620_round5.md`](./stage1_preset_trial_observation_20260620_round5.md) — PASS |
| 現行 PRO UI   | §9.4.5.1 — 3 択 SegmentedControl                                                                                    |
| 制約          | **本番 TOML 自動反映禁止** · 試験枠は tier=trial                                                                    |

---

## 2. UI 構成（5 スロット · 2 層）

### 2.1 本番（常時表示 · 選択可）

| segmentKey  | UI ラベル  | API `pro_race_tactic` | 参考帯（購入率） |
| ----------- | ---------- | --------------------- | ---------------- |
| `standard`  | 標準(堅実) | `null` → standard     | 14〜20%          |
| `focus`     | 利益最大   | `focus`               | 20〜32%          |
| `defensive` | 別券種     | `defensive`           | 10〜14%          |

### 2.2 試験（dev フラグ時のみ · 表示のみ · 選択不可）

| segmentKey         | UI ラベル | API 状態   | 参考帯（購入率） | shadow 根拠                    |
| ------------------ | --------- | ---------- | ---------------- | ------------------------------ |
| `steady`           | 堅実      | **配線済** | 6〜8%            | trial_presets.steady           |
| `l4_participation` | 参戦(L4)  | **配線済** | 10〜14%          | trial_presets.l4_participation |

**注意**: 本番「標準(堅実)」と試験「堅実」は **別スロット** である（購入率帯が異なる）。

---

## 3. 開発フラグ

| 変数                          | 値  | 意味                         |
| ----------------------------- | --- | ---------------------------- |
| `NEXT_PUBLIC_TRIAL_PRESET_UI` | `1` | 試験 2 ボタンを **無効表示** |
| （未設定 · 既定）             | —   | 本番 3 択のみ（現行どおり）  |

実装: `frontend/src/constants/preset-trial-ui.ts` — `isTrialPresetUiEnabled()`

---

## 4. UX 仕様

| 項目     | 仕様                                                               |
| -------- | ------------------------------------------------------------------ |
| 配置     | 本番 3 ボタンの右端に試験 2 ボタン（折り返し可）                   |
| バッジ   | 試験枠に **「試験」** サブラベル（10px · muted）                   |
| 操作     | `disabled` — クリック不可 · tooltip で「API 未配線 · shadow のみ」 |
| tooltip  | 参考帯 · 回収トレードオフの 1 行要約（P3 R1 数値）                 |
| 予測送信 | 試験 segment は **送信しない**（Phase 1）                          |

---

## 5. Phase 2（API 配線 · 2026-06-20）

| 項目         | 内容                                                                                      |
| ------------ | ----------------------------------------------------------------------------------------- |
| API          | `ProRaceTactic` に `steady` · `l4_participation` 追加                                     |
| バックエンド | `preset_trial_runtime.py` — manifest remediation / gate7d · `VANGUARD_TRIAL_PRESET_API=1` |
| フロント     | 試験 2 ボタン **選択可** · `NEXT_PUBLIC_TRIAL_PRESET_UI=1`                                |
| 本番 TOML    | **自動反映禁止**（開発 Shadow のみ）                                                      |

---

## 6. Done 条件（本設計 · Phase 1）

| #   | 条件                                        | 状態 |
| --- | ------------------------------------------- | ---- |
| 1   | 本 doc 起票                                 | ✅   |
| 2   | `webui-guide.md` §9.4.5.4 追記              | ✅   |
| 3   | `preset-trial-ui.ts` 定数 · フラグ          | ✅   |
| 4   | `ProRaceTacticField` 試験ボタン（無効）表示 | ✅   |
| 5   | API 配線                                    | ✅   |

---

## 7. Done 条件（Phase 2）

| #   | 条件                               | 状態 |
| --- | ---------------------------------- | ---- |
| 1   | バックエンド trial preset 解決     | ✅   |
| 2   | predict / dry-run API 受付         | ✅   |
| 3   | Frontend 試験枠選択 → predict 送信 | ✅   |
| 4   | `webui-guide.md` · OpenAPI 同期    | ✅   |

---

## 8. 更新履歴

| 日付       | 内容                                 |
| ---------- | ------------------------------------ |
| 2026-06-20 | 初版 — Phase 1 表示設計 · dev フラグ |
| 2026-06-20 | Phase 2 — API 配線 · UI 選択可       |
