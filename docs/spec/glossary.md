# Vanguard 用語集（Doctrine 翻訳辞書）

## 1. 文書の位置づけ

本書は [`doctrine-integration-plan.md`](../history/plans/doctrine-integration/doctrine-integration-plan.md) §11.4（Doctrine ↔ Vanguard 命名翻訳辞書）の **spec 正本**である。Track A/B/C 等の骨格翻訳は [`docs/README.md`](../README.md) §7 も併読する。

**v2.7 追補**（2026-05-28）: Vol.III §01 の 8 券種定義に **ワイド** を組み込み、WIN5 を補遺券種として分離した内容を §2 に転記する。

## 2. JRA 8 券種（正本順序・v2.7）

Doctrine Vol.III §01・付録 III-A および Vol.V 用語集と整合する。**通常運用の 8 券種**は次の順序で記述する。

単勝 · 複勝 · 枠連 · 馬連 · **ワイド** · 馬単 · 三連複 · 三連単

| JRA（日本語） | Doctrine / 略称      | API `bet_type`   | 備考                                                              |
| ------------- | -------------------- | ---------------- | ----------------------------------------------------------------- |
| 単勝          | —                    | `win`            | —                                                                 |
| 複勝          | —                    | `show`           | —                                                                 |
| 枠連          | —                    | `frame_quinella` | 枠番ペア                                                          |
| 馬連          | —                    | `quinella`       | —                                                                 |
| ワイド        | Quinella Place（WP） | `wide`           | `w_wide` / `ev_threshold_wide` / `wide_pair_topk` 等（Plan §5.4） |
| 馬単          | —                    | `exacta`         | —                                                                 |
| 三連複        | —                    | `trio`           | —                                                                 |
| 三連単        | —                    | `trifecta`       | —                                                                 |

**WIN5（補遺）**: **5 レース連続単勝パリレイ**の特別運用券種。通常 8 券種に含めない。現行 Vanguard 実装は **非対応**。詳細は [`system-design.md`](system-design.md) §5.3。

API・DB キーの完全対応表は [`api-and-data-contract.md`](api-and-data-contract.md) §5.3.1。

## 3. 戦術プリセット関連（v2.6 / v2.7 / v3 · Phase T U4）

**個数の正本（2026-06-11 U4 以降）**: v3 PRO 単レース UI は **選択可能 3 戦術 + 標準** — **標準(堅実)**（`pro_race_tactic=null`）· **利益最大**（`focus`）· **別券種**（`defensive`）。`standard` は週次 MILP 基準面の別名であり UI ボタンではない。

**API キー空間**: OpenAPI / snapshot 互換のため `conservative` · `diversify` · `aggressive` · `gamble` 等は型に残る。**新規 live 選択**は U4 本線 3 択のみ。`conservative` / `diversify` / `aggressive` は **422**（`U4_OFFLINE_PRO_TACTICS`）。詳細: [`tactic_profile.py`](../../src/vanguard/services/tactic_profile.py) · [`webui-guide.md`](webui-guide.md) §9.4.5.1。

| Doctrine / 英語                                          | Vanguard 正本                                                                                                                                     | 備考                                                                                    |
| -------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------- |
| 戦術プリセット / Tactical Preset                         | v3: `pro_race_tactic` ∈ `{null, focus, defensive}`（live UI）                                                                                     | v3: **`StandardRuntimeProfile` + `TacticDelta`** · snapshot `tactic_profile_version=v3` |
| TacticProfile / 戦術プロファイル                         | `src/vanguard/services/tactic_profile.py`                                                                                                         | AUD-12 以降 v3 常時 · legacy v2 env 削除済                                              |
| 不変要素 4 項目 / Tactical Invariants                    | EV ゲート・¼ Kelly（Doctrine 目標 `0.25`・**現行本番**は ⅛ Kelly 半移行 `0.125` — `optimization-design.md` §10.1）・ガードレール・Layer1 純粋契約 | プリセット UI から変更不可（Plan §8.1）                                                 |
| 採用券種マトリクス / Bet Types × Presets Adoption Matrix | [`webui-guide.md`](webui-guide.md) §9.4.5.2a                                                                                                      | v2: `bet_type_weights` / `ev_threshold_add`。legacy: `_TACTIC_BET_MATRIX`               |
| EV 二系統（分析 vs 執行）                                | [`methodology-and-metrics.md`](methodology-and-metrics.md) §3.6                                                                                   | 分析 `ev_strategy` · 執行 `optimization-design.md` §9.3 — **混同禁止**                  |
| 採用ゲート二系統（Stage1 vs 層 A）                       | [`methodology-and-metrics.md`](methodology-and-metrics.md) §3.7                                                                                   | Stage1 `AcceptanceConfig` · 層 A `doctrine_gate1_forward` — **閾値混同禁止**            |

### 3.1 戦術プリセット正本表（Phase T U4 · 2026-06-11 採用）

| 表示名（日本語） | API キー（live 選択） | v3 PRO UI | U4 本線 | 備考                                                                             |
| ---------------- | --------------------- | --------- | ------- | -------------------------------------------------------------------------------- |
| 標準(堅実)       | `null`                | ✅ 既定   | ✅      | `long_horizon` MILP · U4 ワイド除外 · psych v1 標準面                            |
| 利益最大         | `focus`               | ✅        | ✅      | 実行時 `gamble_v1` · MILP 利益最大化。旧 `gamble` / v2 `aggressive` 表示は正規化 |
| 別券種           | `defensive`           | ✅        | ✅      | PG-7 券種直交 · `def_s2_wide_exclude`                                            |
| 保守             | `conservative`        | —         | ❌      | BT 参照用のみ · live **422**                                                     |
| 分散             | `diversify`           | —         | ❌      | 同上                                                                             |
| 積極             | `aggressive`          | —         | ❌      | 同上 · v2 snapshot は UI で「勝負（旧:積極）」→ `focus` に正規化                 |
| 勝負（legacy）   | `gamble`              | —         | ❌      | `focus` の legacy alias · 封印時は **422**                                       |

**廃止 REST**: `GET /api/predictions/single-race-options` は **ルート未登録（404）**（[`api-and-data-contract.md`](api-and-data-contract.md) §4.11）。

設計履歴: [`tactic-preset-v3-design-plan.md`](../history/plans/tactic-preset/tactic-preset-v3-design-plan.md) · PLAY モード廃止（2026-06-04）— [`play_mode_removal_20260604.md`](../analysis/evidence/play_mode_removal_20260604.md)。

## 4. その他（Plan §11.4 抜粋）

| Doctrine               | Vanguard 正本                                                                                                      | 備考                                                                                                                                 |
| ---------------------- | ------------------------------------------------------------------------------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------ |
| rank_ratio             | `popularity / n_horses` · `zone.py` / `features.py`                                                                | Layer1 禁止列。**Portfolio 観測専用**（2026-06-09 開発実装）                                                                         |
| 本格モード / Pro Mode  | 本格運用（PRO）— 本番 UI `/` のみ                                                                                  | [`webui-guide.md`](webui-guide.md) §1.1.6                                                                                            |
| 遊びモード / Play Mode | **廃止（2026-06-04）** — 旧 `session_mode=play`・`var/play_mode/`                                                  | 証跡: [`play_mode_removal_20260604.md`](../analysis/evidence/play_mode_removal_20260604.md)                                          |
| 心理吸収三装置         | (a) `hit_rate_context` ／ (b) 最大連敗開示（PRO 戦術 UI · **#19 正式 GO**）／ (c) 裁量枠 vessel（**#20 正式 GO**） | Plan C#19–C#20 · [minutes 20260609](../analysis/evidence/doctrine_integration_quarterly_psych_absorbers_council_minutes_20260609.md) |
| **券種数は副産物**     | EV ゲート × Kelly — **「最大 N 券種」独立ルールは導入しない**                                                      | Plan R#21 · §6.3 · `optimization-design.md` §10.8.4                                                                                  |
| **回収密度**           | 的中時 1 点 × 倍率 ≧ 投資総額 — Kelly が自動化、PAT で Operator 確認                                               | `webui-guide.md` §9.9.6.1                                                                                                            |
| **EV vs Stake 分離**   | Portfolio（何を買うか）⊥ Stake + Kelly（いくら賭けるか）                                                           | `optimization-design.md` §10.8                                                                                                       |

## 5. 掛け金設計 — BetTypeSpec（C#25 · v2.8.1）

**v2.8.1 追記**（2026-06-01）: C#25 可決に伴い BetTypeSpec を spec 正本化した。

| Doctrine / 英語           | Vanguard 正本                                          | 備考                                                                                |
| ------------------------- | ------------------------------------------------------ | ----------------------------------------------------------------------------------- |
| **BetTypeSpec**           | `src/vanguard/analysis/bet_type_spec.py`               | 8 券種 × `stake_unit_multiplier`（相対比のみ）                                      |
| **stake_unit_multiplier** | `STAKE_UNIT_MULTIPLIER_V1` · `stake_unit_multiplier()` | 三連単 = 1.0 基準。詳細: [`optimization-design.md`](optimization-design.md) §10.8.2 |
| **1 点あたり相対比**      | `apply_stake_unit_multiplier(base_jpy, bet_type)`      | Kelly 出力 × multiplier → 100 円丸め                                                |
| **券種別厚張り/薄張り**   | 複勝/ワイド 3.0 · 三連系 1.0（v1 暫定表）              | 典型点数は **定数化しない**（Plan §11.6）                                           |

**フラグ**: `VANGUARD_BET_TYPE_SPEC=1` + `VANGUARD_BET_TYPE_SPEC_BUDGET_NEUTRAL=1`（**2026-06-02 Prod GO · 案 C**）。正本は [`system-design.md`](system-design.md) §5.3 · [合議 2026-06-12](../analysis/evidence/p0_b2_b3_council_decisions_20260612.md)。`.env.example` / `.env.production.example` は **1/1** · compose 未設定時は `${…:-0}` で OFF。

完全一覧は [`doctrine-integration-plan.md`](../history/plans/doctrine-integration/doctrine-integration-plan.md) §11.4 を参照する。
