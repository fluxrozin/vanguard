# 戦術プリセット v3 — O1 実装・実験計画

Status: **O1 完了（O1-a〜e · 2026-06-03）** — O2 OOF 着手可 · 本番反映不可  
実装証跡: [`tactic_preset_v3_o1_implementation_20260603.md`](../../../analysis/evidence/tactic_preset_v3_o1_implementation_20260603.md)  
レビュー証跡: [`tactic_preset_v3_o1_plan_review_20260603.md`](../../../analysis/evidence/tactic_preset_v3_o1_plan_review_20260603.md)  
前提: Phase O0 **設計凍結** · 合議 8/8 PASS — [`tactic_preset_v3_o0_consensus_20260603.md`](../../../analysis/evidence/tactic_preset_v3_o0_consensus_20260603.md)  
O0 計画: [`tactic-preset-v3-design-plan.md`](../tactic-preset/tactic-preset-v3-design-plan.md)  
詳細設計: [`tactic-preset-v3-design.md`](../tactic-preset/tactic-preset-v3-design.md)  
v2 実装正本: [`tactic-preset-redesign-plan.md`](../tactic-preset/tactic-preset-redesign-plan.md) · [`tactic-preset-redesign-design.md`](../tactic-preset/tactic-preset-redesign-design.md)

> **PLAY 廃止（2026-06-04）**: O1 計画内の「PLAY で勝負非表示」ゲートは **obsolete**。PLAY モード削除済（[`play_mode_removal_20260604.md`](../../../analysis/evidence/play_mode_removal_20260604.md)）。

---

## 0. 文書の目的

O0 で凍結した **StandardRuntimeProfile + TacticDelta · 四戦術 · selector 契約** を、**最小縦切りでコードに反映**する。本 Phase の成果は **staging 検証可能な実装**であり、**本番 GO · flag 本番 ON · 層 C 採用**は **O2 合議**とする。

### 0.1 O1 が答える問い

1. **v2 絶対定数を v3 Delta 解決に置き換える方法** — `extract_standard` / `apply_tactic_delta`
2. **`aggressive` キーの breaking change を安全に出す方法** — v2 実体 → `gamble` · 新 `aggressive` 追加
3. **PRO 本線を selector 契約に揃える方法** — `single_race_opt` + `select_tactic_race_tickets`
4. **O1 内でどこまで検証するか** — 単体 · smoke · v3 BT スクリプト準備（構造 OOF は O2）

### 0.2 スコープ境界

| In scope（O1）                                   | Out of scope（O2 以降）                         |
| ------------------------------------------------ | ----------------------------------------------- |
| Delta 正本 · `gamble` リネーム · 新 `aggressive` | 本番 `VANGUARD_TACTIC_PROFILE_V2` 削除（TP-O5） |
| PRO UI 4 戦術 + 標準 · PLAY で勝負非表示         | 本番 TOML 週次自動同期                          |
| `max_participation` objective 追加               | Optuna / grid による Delta 最適化               |
| selector 配線 · snapshot 表示互換                | O2 Gate · 層 C `T_preset` 採用合議              |
| OpenAPI + frontend types 同期                    | v31 E5 / Phase N / D6 ゲート                    |
| R#19 / plan.md 本文同期                          | §6.1 構造指標の最終 GO 判定                     |
| v3 キー対応 BT スクリプト                        | 本番 flag ON                                    |

### 0.3 着手条件（O0 §4.4 から）

- [x] O0 合議チェックリスト 8/8 PASS
- [x] 本 O1 計画の関係者レビュー — [`tactic_preset_v3_o1_plan_review_20260603.md`](../../../analysis/evidence/tactic_preset_v3_o1_plan_review_20260603.md) **PASS**
- [x] PR 系列確定 — **O1-PR1→PR5 単一 train · 順次マージ**（§3）

---

## 1. 現状ギャップ（O1 開始時点）

| 項目                  | 現行コード                                       | O1 目標                                                |
| --------------------- | ------------------------------------------------ | ------------------------------------------------------ |
| 正本                  | `TacticProfile` 絶対定数 3 件                    | `StandardRuntimeProfile` + `TacticDelta` 4 件          |
| `_AGGRESSIVE`         | v2 勝負（MILP · 単勝/馬単）                      | **`_GAMBLE`** へ改称 · 新 **`_AGGRESSIVE`** = 参戦機会 |
| `get_tactic_profile`  | `conservative` / `diversify` / `aggressive` のみ | **`gamble` 追加** · `aggressive` は新定義              |
| `TacticObjectiveMode` | 3 種                                             | **`max_participation` 追加**                           |
| PRO UI 予測           | `strategy_mode=long_horizon` 固定                | 戦術選択時 **`single_race_opt`**                       |
| selector 分岐         | v2 3 キーのみ `select_tactic_race_tickets`       | **4 キー全件** + Delta 解決後 params                   |
| Frontend UI           | 3 戦術（積極 = v2 勝負意味の hints）             | **4 戦術 + 勝負** · hints 分離                         |
| API `ProRaceTactic`   | `gamble` 列挙は存在 · 未配線                     | **gamble 完全配線**                                    |
| BT dashboard          | v2 3 preset · `aggressive`=MILP                  | v3 4 preset · **`gamble`=MILP · `aggressive`=greedy**  |

参照コード:

- `src/vanguard/services/tactic_profile.py` — v2 正本
- `src/vanguard/services/prediction_service.py` L1747 — selector 分岐
- `frontend/src/components/v2/v2-pro-race-detail-view.tsx` L112 — `long_horizon` 固定
- `frontend/src/constants/pro-race-tactic.ts` — API キーは v3 準備済 · UI は v2 3 択

---

## 2. Phase 分解

```text
O1-a  Delta 基盤 ──→ O1-b  gamble/積極 ──→ O1-c  selector 配線
        │                      │                      │
        └──────────────────────┴──────────────────────┘
                               │
                    O1-d  UI/API 同時リリース
                               │
                    O1-e  O1 内検証 + docs 同期
                               │
                         Gate O1（O2 着手可）
```

**原則**: preset 単独 PR は **禁止**。O1-c（selector）と O1-d（UI/API）は **同一リリース train** でマージする。

---

## 3. PR 系列と依存

| PR         | Phase | 内容                                                                                         | 依存                 | マージ条件                                |
| ---------- | ----- | -------------------------------------------------------------------------------------------- | -------------------- | ----------------------------------------- |
| **O1-PR1** | O1-a  | `StandardRuntimeProfile` · `TacticDelta` · `extract_standard_surface` · `apply_tactic_delta` | —                    | 単体緑 · v2 3 戦術の写像回帰（数値同等）  |
| **O1-PR2** | O1-b  | `_GAMBLE` リネーム · 新 `_AGGRESSIVE` · `max_participation` · `TacticProfileVersion=v3`      | PR1                  | gamble/aggressive 単体 · migration テスト |
| **O1-PR3** | O1-c  | `prediction_service` selector 4 キー · `performance_dashboard` v3 キー                       | PR2                  | AC 回帰 · smoke 1 レース × 4 戦術         |
| **O1-PR4** | O1-d  | Frontend 4 戦術 UI · hints · snapshot 表示 · OpenAPI export                                  | PR2+PR3 **同 train** | `quality:frontend` · API schema sync      |
| **O1-PR5** | O1-e  | R#19 docs · webui-guide · BT スクリプト v3 · O1 evidence 雛形                                | PR1–4                | `quality` 全件 · Gate O1 チェックリスト   |

**リリース単位**: PR3+PR4 は **分割レビュー可**だが **デプロイはセット**（breaking `aggressive` 意味変更）。

---

## 4. Phase 詳細

### Phase O1-a — StandardRuntimeProfile + TacticDelta 基盤（**完了 · 2026-06-03**）

**目的**: v2 `apply_tactic_profile_to_portfolio_params(base, tactic)` の「base 部分継承」を廃止し、**標準正本 + Delta** に一本化する。

| 成果物                                                   | ファイル                                                                          |
| -------------------------------------------------------- | --------------------------------------------------------------------------------- |
| `StandardRuntimeProfile` TypedDict / dataclass           | `src/vanguard/services/tactic_profile.py`（リファクタ）                           |
| `TacticDelta` 定義（加算/倍率/上書きフィールド）         | 同上                                                                              |
| `extract_standard_surface(base: PortfolioParams)`        | 同上 — TOML 読込 + user `B_0` overlay 後の標準面                                  |
| `apply_tactic_delta(standard, delta) -> PortfolioParams` | 同上                                                                              |
| v2 互換ラッパ                                            | `apply_tactic_profile_to_portfolio_params` → 内部で Delta 解決（段階的削除は O2） |

**インターフェース契約**（design §5.1）

```text
base ← load PortfolioParams
standard ← extract_standard_surface(base)
if pro_race_tactic is null:
    params ← standard（PortfolioParams として materialize）
else:
    params ← apply_tactic_delta(standard, TACTIC_DELTAS[tactic])
```

**Delta 禁止フィールド**（design §5.2）: Kelly 分数 · Layer1 · ガードレール根幹 · EV ゲート根幹 — 単体テストで assert。

**倍率規則（O1 合議で固定）**: `w_*` は **Delta が非 null の券種のみ上書き**、null は standard 継承。`budget_ratio` は `floor(B_0 * ratio)` で B_disp。

**テスト**

- `tests/unit/services/test_tactic_profile.py` — 新規/拡張
  - `extract_standard` が TOML 主要フィールドを保持
  - v2 3 戦術: Delta 解決結果 = 現行 `apply_tactic_profile` 出力（**bitwise 同等は不要 · 主要フィールド一致**）
  - Delta が禁止フィールドを触らないこと

**Gate O1-a**: `uv run task quality:backend` · flag ON/OFF 双方で standard 経路が従来と同一

---

### Phase O1-b — gamble リネーム + 新 aggressive + max_participation（**完了 · 2026-06-03**）

**目的**: Doctrine §07 の **積極/勝負分離**をコード正本に反映する。

| 変更                      | 詳細                                                        |
| ------------------------- | ----------------------------------------------------------- |
| `_AGGRESSIVE` → `_GAMBLE` | v2 数値束を **そのまま** `tactic="gamble"` に移行           |
| 新 `_AGGRESSIVE`          | design §4.2 方針値 — **v2 `_AGGRESSIVE` 流用禁止**          |
| `ProTacticKey`            | `"conservative" \| "diversify" \| "aggressive" \| "gamble"` |
| `TacticObjectiveMode`     | **`max_participation` 追加**                                |
| selector 重み             | `tactic_race_selector.py` — `max_participation` 分岐        |

**新 aggressive（積極）方針値（O1 初期 · O2 で tuning）**

| 要素               | 初期値                                                                                  |
| ------------------ | --------------------------------------------------------------------------------------- |
| `objective_mode`   | `max_participation`                                                                     |
| `budget_ratio`     | `1.00`                                                                                  |
| `selector_mode`    | `greedy_marginal`                                                                       |
| 軸馬               | `min_distinct_horses=1` · `max_distinct_horses=2`                                       |
| 券種 primary/adopt | 単勝 · 馬連 · ワイド（design §4.2）                                                     |
| `min_tickets_gate` | `1`（低め）                                                                             |
| `min_eri_add`      | `0.0`（勝負より緩い）                                                                   |
| objective weights  | `ticket_count_weight` ↑ · `concentration_penalty` ↓ · `min_total_expected_profit_jpy=0` |

**gamble（勝負）**: v2 `_AGGRESSIVE` と同一（MILP · `max_expected_profit` · 単勝/馬単中心）。

**後方互換**（design §3.3 · O0 §4.3）

| 入力                                                  | O1 挙動                                                   |
| ----------------------------------------------------- | --------------------------------------------------------- |
| 保存 snapshot `pro_race_tactic=aggressive`（v2 時代） | UI 表示 **「勝負（旧:積極）」** · 内部解決は **`gamble`** |
| v3 API/UI `aggressive`                                | **新積極**                                                |
| PLAY                                                  | **`gamble` 非表示**（Vol.VI §06）                         |

**テスト**

- migration: snapshot `aggressive` → resolves to `gamble` profile
- 新 `aggressive` ≠ `gamble` on: selector_mode · objective_mode · bet_type_weights
- `max_participation` が ticket_count 項を優先すること（合成候補フィクスチャ）

**Gate O1-b**: v2 AC-01〜13 の **gamble 経路**が v2 aggressive と同等 · 新 aggressive は **四戦術中 BET レース数最大**（smoke 固定 fixture · 勝負は対象外）

**レガシー解決（O1-b 必須 · レビュー R11）**

| 層       | 成果物                                                                                      |
| -------- | ------------------------------------------------------------------------------------------- |
| Backend  | `resolve_legacy_pro_race_tactic(raw, *, context)` — v2 snapshot `aggressive` → **`gamble`** |
| Frontend | `normalizeProRaceTacticForUi` — legacy 表示「勝負（旧:積極）」                              |
| 監査     | `resolved_tactic` · `legacy_aggressive_remapped` を structlog                               |

---

### Phase O1-c — selector 配線（必須同梱）（**完了 · 2026-06-03**）

**目的**: design §6 — 四戦術は **`strategy_mode=single_race_opt` + `select_tactic_race_tickets`** を正本とする。

| 成果物              | ファイル                                                                                                                |
| ------------------- | ----------------------------------------------------------------------------------------------------------------------- |
| selector 4 キー分岐 | `prediction_service._select_tickets_by_strategy_mode` — `gamble` 追加 · Delta 解決後 params                             |
| 予測リクエスト解決  | `prediction_race_inference.py` — `pro_race_tactic` 指定時 `strategy_mode=single_race_opt`                               |
| PRO UI 予測 body    | `v2-pro-race-detail-view.tsx` — 戦術選択時 `single_race_opt` · 標準時 `long_horizon`                                    |
| BT selector 写像    | `performance_dashboard_preset_backtest_milp.py` — v3 4 キー · per-tactic selector                                       |
| BT キー 5 束        | `performance_dashboard_preset_backtest.py` — `BACKTEST_PRESET_KEYS` + `DASHBOARD_PRESET_TO_TACTIC` に **`gamble` 追加** |
| 研究スクリプト列挙  | `standard_v3_ablation.py` · `standard_v3_audit_collect.py` · `preset_experiment_pipeline.py` — 3 キー hardcode 追随     |
| 監査ログ            | `tactic_profile_version="v3"` · resolved tactic key                                                                     |

**BT selector 写像（O1 確定）**

| dashboard preset | `pro_race_tactic`    | BT `selector_mode` |
| ---------------- | -------------------- | ------------------ |
| conservative     | conservative         | greedy             |
| diversify        | diversify            | greedy             |
| aggressive       | aggressive（新積極） | **greedy**         |
| gamble           | gamble（勝負）       | **milp**           |
| standard         | —                    | 対象外             |

**禁止**: O1-c なしで O1-b を staging に出すこと（preset のみ先行）。

**テスト**

- `test_prediction_service.py` — 4 戦術で `select_tactic_race_tickets` 呼出し
- `test_prediction_race_inference.py` — マルチユーザー · 同一戦術 · 異なる `B_0`
- smoke: dev 1 レース · 4 戦術 · gate_reasons 非空/空の妥当性

**Gate O1-c**: PRO 詳細画面で戦術変更 → 再予測が **single_race_opt 監査ログ**を出す

---

### Phase O1-d — Frontend / API 同時リリース（**完了 · 2026-06-03**）

**目的**: breaking `aggressive` 意味変更を **UI/API 同一デプロイ**で吸収する。

| 成果物               | ファイル                                                                                          |
| -------------------- | ------------------------------------------------------------------------------------------------- |
| 4 戦術 UI choices    | `frontend/src/constants/pro-race-tactic.ts`                                                       |
| hints 分離           | 積極=参戦 · 勝負=期待値 · gamble hints 追加                                                       |
| `ProRaceTacticField` | `frontend/src/components/v2/pro-race-tactic-field.tsx` — 4 ボタン + 標準                          |
| PLAY 非表示          | session_mode=play で `gamble` 除外                                                                |
| OpenAPI              | `models/prediction.py` · `uv run task api:export-openapi`                                         |
| Frontend types       | `npm --prefix frontend run types:generate:api`                                                    |
| budget caps API      | `get_pro_race_tactic_budget_caps` · **`gamble` 追加**（Delta `budget_ratio`）                     |
| legacy preset 表示   | `build_single_race_option_presets` — flag ON 時は **参考表示のみ** · 実行正本 = Delta（doc 明記） |

**UI ラベル（確定）**

| キー         | ラベル |
| ------------ | ------ |
| null         | 標準   |
| conservative | 保守   |
| diversify    | 分散   |
| aggressive   | 積極   |
| gamble       | 勝負   |

**Gate O1-d**: `uv run task quality:frontend` · CI `api-schema-sync` 相当 · webui §9.4.5 ドラフト更新（正本化は O1-e）

---

### Phase O1-e — O1 内検証 · docs 同期 · O2 準備（**完了 · 2026-06-03**）

**目的**: O2 OOF の入力を整え、R#19 差分を plan 本文に反映する。

#### 4.1 単体・結合（O1 ゲート）

| チェック      | コマンド / 条件                                      |
| ------------- | ---------------------------------------------------- |
| Backend 品質  | `uv run task quality:backend`                        |
| Frontend 品質 | `uv run task quality:frontend`                       |
| AC-01〜13     | v3 4 キーで再実行 · gamble = 旧 aggressive 期待      |
| 禁止 Delta    | 単体 assert                                          |
| flag          | **`VANGUARD_TACTIC_PROFILE_V2` 維持** · 本番 ON なし |

#### 4.2 O1 smoke BT（構造確認 · GO 判定は O2）

**目的**: v3 キーで artifact が生成され、**参戦数順 · selector 写像**が破綻しないことを確認する。§6.1 最終 GO は O2。

```bash
# O1-e でスクリプトを v3 4 preset 対応後
uv run task analysis:build-preset-backtest-milp
# 出力: artifacts/monitoring/preset_backtest_milp.json
# note: tactic_profile_version=v3 · selector_per_tactic=true · keys=4
```

**O1 smoke 期待（構造 · 順序のみ）**

| 指標                 | O1 期待順序                                                                                           |
| -------------------- | ----------------------------------------------------------------------------------------------------- |
| BET レース数（参戦） | **`aggressive`（積極）= 四戦術中最大** · `conservative` 最小 · **`gamble` は最大保証なし**（EV 選別） |
| selector             | 積極/保守/分散=greedy · 勝負=milp                                                                     |
| n_bets               | 各 preset > 0（層 O 正常化維持）                                                                      |

**退避**: v2 artifact を `preset_backtest_milp_v2_baseline_20260530.json` として参照保持（O2 比較用）。

#### 4.3 docs 同期（O1 必須）

| 文書                                 | 内容                                                                    |
| ------------------------------------ | ----------------------------------------------------------------------- |
| `doctrine-integration-plan.md`       | R#19 · §5.17.6.5 — 四戦術 + 積極/勝負分離                               |
| `docs/spec/webui-guide.md` §9.4.5    | 5 表示（標準+4）· PLAY 勝負非表示                                       |
| `docs/spec/api-and-data-contract.md` | `pro_race_tactic` 列挙 · breaking note                                  |
| `optimization-design.md` §10.7       | Delta 解決 · selector 契約                                              |
| O1 evidence 雛形                     | `docs/analysis/evidence/tactic_preset_v3_o1_implementation_20260603.md` |

#### 4.4 O2 引き渡し物

- v3 BT artifact + v2 baseline パス
- §6.1 再評価用チェックリスト（design §6.1 継承 · 4 戦術版）
- 未達 monitoring 項目（v2 OOF 3/6）の再検証計画
- Gate O2 NO_GO 条件（v2 §6.3 継承 + 積極参戦順）

---

## 5. Gate O1 — O1 完了判定

O1 完了 = **O2 OOF 着手可**。本番反映は **不可**。

| #   | 項目          | 判定基準                                                                                        |
| --- | ------------- | ----------------------------------------------------------------------------------------------- |
| G1  | Delta 解決    | 4 戦術すべて `apply_tactic_delta` 経由 · standard 単独経路維持                                  |
| G2  | gamble 移行   | v2 `_AGGRESSIVE` = v3 `_GAMBLE`（数値同等）                                                     |
| G3  | 新 aggressive | `max_participation` · greedy · v2 aggressive 数値と **不一致** · **四戦術中 BET 最大**（smoke） |
| G4  | selector 同梱 | PRO 戦術 → `single_race_opt` + `select_tactic_race_tickets` × 4                                 |
| G5  | UI/API 同時   | 4 戦術 UI · OpenAPI · types 同期 · snapshot 表示互換                                            |
| G6  | PLAY          | `gamble` 非表示                                                                                 |
| G7  | 品質          | `uv run task quality` 通過                                                                      |
| G8  | 禁止遵守      | v31 E5/D6 未着手 · preset 単独先行なし · 不変 4 要素 Delta 未触                                 |
| G9  | flag          | 本番 ON 操作なし · TP-O5 未実施                                                                 |
| G10 | evidence      | O1 implementation evidence 起票 · smoke BT artifact パス記録                                    |

**Non-goal（O1）**: §6.1 6/6 PASS · 本番 staging GO · `VANGUARD_TACTIC_PROFILE_V2` 削除

---

## 6. 実験設計（O1 smoke · O2 本番 BT への接続）

### 6.1 仮説（O2 で検証 · O1 は配線確認のみ）

| ID  | 仮説                                       | O1 で確認すること                           |
| --- | ------------------------------------------ | ------------------------------------------- |
| H1  | 新積極は四戦術中 BET レース数最大          | smoke fixture / BT n_bets 順序              |
| H2  | 勝負は v2 積極と ROI/hit プロファイル近似  | gamble = v2 aggressive BT 差分 ≤ 許容（O2） |
| H3  | 保守/分散は v2 写像維持                    | O1-a 回帰テスト                             |
| H4  | §6.1 未達 3 指標（v2）が積極分離で改善余地 | O2 で再計測                                 |

### 6.2 対照

| 臂  | 内容                                             |
| --- | ------------------------------------------------ |
| A   | v2 baseline artifact（2026-05-30）               |
| B   | O1 smoke v3 artifact（4 キー · 正しい selector） |
| C   | O2 tuning 後（O1 スコープ外）                    |

### 6.3 O1 実験ログ（テンプレ）

| 実行日     | コミット | artifact                                         | 結果             | 備考                                                          |
| ---------- | -------- | ------------------------------------------------ | ---------------- | ------------------------------------------------------------- |
| 2026-06-03 | 5f8427d  | `artifacts/monitoring/preset_backtest_milp.json` | **Gate O1 PASS** | smoke: 積極 n_races=3292 最大 · selector 4/4 · docs R#19 同期 |

---

## 7. リスクと緩和

| リスク                                | 緩和                                                                    |
| ------------------------------------- | ----------------------------------------------------------------------- |
| `aggressive` breaking change          | UI/API 同 train · snapshot 表示 `gamble` 解決                           |
| PRO `long_horizon` 変更で標準経路退行 | 標準（null）は **従来どおり long_horizon** · 戦術時のみ single_race_opt |
| 新積極が v2 勝負と混同                | `objective_mode` · 監査ログ · evidence 命名 `v3_active`                 |
| Delta 倍率規則の曖昧さ                | O1-a PR で `w_*` 上書き規則を単体固定                                   |
| BT が v2 3 キーのまま                 | O1-c で dashboard 更新を **Gate O1-c 必須**                             |
| マルチユーザー執行差分                | `test_prediction_race_inference.py` 2 user ケース                       |

---

## 8. ロールバック

| 段階                | 操作                                                                                    |
| ------------------- | --------------------------------------------------------------------------------------- |
| O1 開発中           | feature ブランチ revert · `VANGUARD_TACTIC_PROFILE_V2=0`                                |
| O1 マージ後 staging | v3 コード + flag OFF で v2 相当経路（互換ラッパ維持期間）                               |
| O1 問題時           | **O2 着手停止** · hotfix で UI を 3 戦術に戻さない（意味混乱）— flag OFF + revert train |

v2 Gate 2 staging 判定は **v2 定義のまま有効**。v3 採用は **O2 別 GO**。

---

## 9. v2 計画との対応

| v2 Phase         | v3 O1                                  |
| ---------------- | -------------------------------------- |
| 1a TacticProfile | O1-a/b Delta 化 + gamble               |
| 1b selector      | O1-c 拡張（4 キー）                    |
| 1c stake/cover   | 変更最小（v2 維持 · Delta 経由で同値） |
| Phase 2 OOF      | **O2**（O1 は smoke のみ）             |

---

## 10. タッチポイント一覧

| 領域                 | ファイル                                                                                                                                                               |
| -------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Delta 正本           | `src/vanguard/services/tactic_profile.py`                                                                                                                              |
| objective / selector | `src/vanguard/analysis/tactic_race_selector.py`                                                                                                                        |
| 予測・配線           | `src/vanguard/services/prediction_service.py` · `prediction_race_inference.py`                                                                                         |
| BT                   | `performance_dashboard_preset_backtest_milp.py` · `performance_dashboard_preset_backtest.py`                                                                           |
| 研究（列挙のみ）     | `standard_v3_ablation.py` · `standard_v3_audit_collect.py` · `preset_experiment_pipeline.py`                                                                           |
| legacy 解決          | `tactic_profile.py` または `prediction_service.py` — `resolve_legacy_pro_race_tactic`                                                                                  |
| budget caps          | `prediction_service.get_pro_race_tactic_budget_caps` · `build_single_race_option_presets`                                                                              |
| API                  | `src/vanguard/models/prediction.py`                                                                                                                                    |
| Frontend             | `frontend/src/constants/pro-race-tactic.ts` · `pro-race-tactic-field.tsx` · `v2-pro-race-detail-view.tsx`                                                              |
| テスト               | `tests/unit/services/test_tactic_profile.py` · `test_prediction_service.py` · `test_prediction_race_inference.py` · `tests/unit/analysis/test_tactic_race_selector.py` |
| docs                 | `doctrine-integration-plan.md` · `webui-guide.md` · `api-and-data-contract.md`                                                                                         |
| evidence             | `docs/analysis/evidence/tactic_preset_v3_o1_implementation_*.md`                                                                                                       |

---

## 11. 計画レビュー（2026-06-03）

証跡: [`tactic_preset_v3_o1_plan_review_20260603.md`](../../../analysis/evidence/tactic_preset_v3_o1_plan_review_20260603.md)

**判定**: **PASS** — O0 再合議不要 · **O1-PR1 着手可**

レビューで計画へ反映した追補: §4 O1-b レガシー解決 · §4 O1-c BT 5 束 · §4 O1-d budget caps / legacy preset 整理 · §4.2 smoke 参戦順 · §10 タッチポイント拡張。

---

## 改訂履歴

| 日付       | 内容                                                                                                              |
| ---------- | ----------------------------------------------------------------------------------------------------------------- |
| 2026-06-03 | 初版 — O0 合議後 O1 実装・実験計画起票                                                                            |
| 2026-06-03 | O1-a 完了 — `extract_standard_surface` · `TacticDelta` · `apply_tactic_delta` · `resolve_tactic_portfolio_params` |
| 2026-06-03 | O1-e 完了 — smoke BT · v2 baseline 退避 · docs R#19 同期 · Gate O1 PASS evidence                                  |
