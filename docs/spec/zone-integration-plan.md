# Zone Doctrine 統合計画（Vol.1–4 正本化）

## 1. 文書の目的

本書は、`work/materials/keiba_strategy_vol1–4.html` で体系化された馬券戦略思想を **vanguard の運用正本**（`docs/spec`・`docs/guide`・TOML・コード）へ段階的に取り込むための計画書である。

背景として、Vol.1–4 は次の役割を持つ。

| 巻     | タイトル                  | 役割                                                                  |
| ------ | ------------------------- | --------------------------------------------------------------------- |
| Vol.01 | The Anatomy of Betting    | 8 券種・三派閥・買い方 5 型・生存 3 則                                |
| Vol.02 | The Operator's Manual     | ML 移植・チェックリスト I–VI・ケリー基準・破産確率                    |
| Vol.03 | The Zone Doctrine         | Zone A/B/C レンズ・signed KL 解釈マトリクス・Protocol A/B/C・日次配分 |
| Vol.04 | The Integration Blueprint | 3 トラック・12 週ロードマップ・Optuna 和解・Gate 1–3                  |

Vol.04 は取り込みのプロセス設計として優れているが、スコープが Vol.02 中心であり、Vol.01 / Vol.03 の正本化と `docs/` 昇格が計画に不足している。本書は **Vol.04 の骨格を採用しつつ、4 巻全体のカバレッジに拡張** したものである。

### 1.1 関連正本

- 戦略方針: [`strategy-and-roadmap.md`](../guide/strategy-and-roadmap.md)
- 直近キュー: [`execution-backlog.md`](../guide/execution-backlog.md)
- Layer1 / Decision 境界: [`layer1-decision-layer-spec.md`](layer1-decision-layer-spec.md)
- 特徴量選択: [`feature-selection-protocol.md`](feature-selection-protocol.md)
- 最適化設計: [`optimization-design.md`](optimization-design.md)
- ポートフォリオ予算: [`portfolio-budget.md`](portfolio-budget.md)
- 週次運用: [`operations-guide.md`](../guide/operations-guide.md)
- 中長期トラック: [`future-work-track.md`](future-work-track.md)

---

## 2. 三つの構造的衝突（Vol.04 §01 を拡張）

Vol.1–4 の思想を vanguard に取り込むには、次の 3 衝突を認識したうえで設計する必要がある。

### 2.1 Optuna 正本が別の目的関数で固定済み

既存 `best_portfolio_config.toml` は **ROI / DD / Sharpe / turnover の合成スコア** を最大化した結果であり、Zone 配分・¼ Kelly・skip 重視といった Vol.1–3 の制約は **探索空間外** である。ドキュメントだけ Vol.03 を採用しても、次回 Optuna を回せば再び逆の正本が出る。

**対応**: §5「Optuna 正本との和解」で制約ペナルティを定義する。

### 2.2 レイヤー責務の未整理

Vol.02 の項目はレイヤーが混在する（KL は Decision 領域、人気帯 loss は Layer1 領域、¼ Kelly は Portfolio 領域）。計画なしに足すと同一概念が 3 箇所に重複実装される。

**対応**: §3「トラック責務マップ」で配置を固定する。

### 2.3 検証鎖の重量

Layer1 に触れる変更は `profitability_runner → meta_dataset → meta_model → portfolio_optimizer → L2a → weekly_pipeline → single_race` の全鎖再実行を要求する。A2 打ち切り後のリソースと衝突する。

**対応**: Track A → B → C の下流→上流順で積み、各トラックは独立に Gate 通過可能とする。

---

## 3. 3 トラック責務マップ

### 3.1 概要

| Track | 名称              | 触るレイヤー     | 検証起点                      | 期間目安                | 中止リスク |
| ----- | ----------------- | ---------------- | ----------------------------- | ----------------------- | ---------- |
| **A** | Portfolio 執行    | Portfolio のみ   | `portfolio_optimizer` → L2a   | 4 週 + Shadow 4 週      | 低         |
| **B** | EV 精度 / API     | Meta + Portfolio | `build_meta_dataset` → L2a    | +4 週 + Shadow 4 週     | 中         |
| **C** | Layer1 / Decision | 全層             | `profitability_runner` → 全鎖 | +8 週以上 + Shadow 4 週 | 高         |

Track A は B に影響しない。B は C に影響しない。**下流→上流の独立性**が設計上の核心である。

### 3.2 Track A — Portfolio 執行のみ（Layer1 不変）

#### Mission

Layer1 の純粋契約を壊さず、**Portfolio 層と運用契約だけ** で Vol.1–3 思想の核を取り込む。

#### スコープ

| ID  | 項目                                                     | 出典                                        | 載せ先                                        |
| --- | -------------------------------------------------------- | ------------------------------------------- | --------------------------------------------- |
| A1  | ¼ Kelly 本番化 (`staking_mode=fractional_kelly`)         | Vol.02 §05 / Vol.03 step vi                 | `budget_profile` TOML + `operations-guide.md` |
| A2  | skip リスト執行版（障害・新馬・未勝利除外）              | Vol.01 生存 3 則② / Vol.02 §06 / Vol.03 §05 | `portfolio_simulator`                         |
| A3  | NO_BET 強化（`min_race_ev` 引き上げ）                    | Vol.02 §03-05 / Vol.03 §06                  | `best_portfolio_config.toml`                  |
| A4  | Zone B soft weight（EV 計算に rank 補正）                | Vol.03 Protocol B                           | `portfolio_simulator`                         |
| A5  | Zone 別 EV 閾値（A: ≥1.02, B: ≥1.15, C: ≥1.30）          | Vol.03 §03 / §07 step v                     | `PortfolioParams` + TOML                      |
| A6  | Zone A/B/C 予算帯（30/55/10%）                           | Vol.03 §04                                  | Optuna 制約 + `PortfolioParams`               |
| A7  | 警戒シグナル執行版（馬場急変→取引半減、少頭数→単複のみ） | Vol.03 §06                                  | `portfolio_simulator`                         |
| A8  | Optuna 制約注入（§5 で詳述）                             | Vol.04 §04                                  | `portfolio_optimizer.py`                      |
| A9  | bankroll 更新ルール文書化                                | Vol.02 §05                                  | `operations-guide.md`                         |

#### スコープ外

Layer1 の loss 変更、人気帯 weighted loss、PL 同時分布の全面導入、Decision 配線、KL hard filter。

### 3.3 Track B — EV 精度向上（Layer1 不変）

#### Mission

Track A の上に積む **精度レイヤー**。Layer1 出力（勝率スカラー）はそのまま、後段で同時着順分布・キャリブレーション・券種別 EV を高精度化する。

#### スコープ

| ID  | 項目                                                     | 出典                           | 載せ先                                  |
| --- | -------------------------------------------------------- | ------------------------------ | --------------------------------------- |
| B1  | PL 同時分布 → `portfolio_simulator` 本格導入             | Vol.02 §07-05 / Vol.03 step iv | `portfolio_simulator`                   |
| B2  | 事後キャリブレーション（isotonic/Platt 採用検討）        | Vol.02 §07-04                  | `model.py` 後段 / `bet_type_calibrator` |
| B3  | 校正器 floor 根本対策（複勝 1.1 張り付き）               | Vol.02 §07-04                  | `bet_type_calibrator`                   |
| B4  | signed KL → Portfolio EV 補正（soft weight）             | Vol.03 §02 / §07 step ii–iii   | `portfolio_simulator` or Decision 前段  |
| B5  | Zone 別ルールマッチング（buy / warn / skip）             | Vol.03 §02 解釈マトリクス      | 新モジュール or `portfolio_simulator`   |
| B6  | 単体レース統一（`single_race_optimizer` との二系統解消） | Vol.04 Track B                 | `single_race_optimizer`                 |

#### 依存関係

Track A の制約付き Optuna が完了し新正本が確定した後に着手する。A の正本が確定しないと B の改善効果が測定不能である。

### 3.4 Track C — Layer1 / Meta / Decision 再設計

#### Mission

Vol.1–3 の最も野心的な項目群。Layer1 への学習重み変更、race-level 特徴量、Decision の本番配線を含む。A2 で棄却済みの `roi_proxy_weight` を再挑戦するには **新規 ablation 証跡** が必須である。

#### スコープ

| ID  | 項目                                               | 出典                           | 載せ先                               |
| --- | -------------------------------------------------- | ------------------------------ | ------------------------------------ |
| C1  | 人気帯 weighted loss（A2 棄却歴を越える設計）      | Vol.02 §07-02                  | `model.py`                           |
| C2  | レース信頼度 weighted loss                         | Vol.02 §07-01                  | `model.py`                           |
| C3  | race-level 特徴量（ペース構成、馬場バイアス）      | Vol.02 §03-01 / §06            | `features.py` + `data_loader.py`     |
| C4  | 異質モデル統合（Transformer / GNN / PL ranking）   | Vol.02 §07-03 / P5-1           | `model.py` + 新モジュール            |
| C5  | Decision 配線（Shadow → 本番、KL hard filter）     | Vol.02 §04 / Vol.03 §02        | `decision_*` + `portfolio_simulator` |
| C6  | 学習データ skip（新馬・障害の exclusion）          | Vol.02 §06                     | `data_loader.py`                     |
| C7  | レース性質別 Zone 配分（G1/ハンデ/条件戦）         | Vol.03 §05                     | Meta or Portfolio 前段               |
| C8  | anchor_candidates / partner_candidates（軸・相手） | Vol.01 §02 / Vol.03 Protocol B | 新モジュール                         |

#### 前提条件

Track A + B が安定運用に入り、新正本が **4 週以上の Shadow で機能** していること。A2 打ち切り後のリソース再配分が完了していること。満たされない限り Track C は **研究レーン** に留める。

---

## 4. 4 巻→正本 対応表（全量マップ）

各巻の「良いところ」が、どの Track で、どの正本に載るかを一覧する。

### 4.1 Vol.01 — The Anatomy of Betting

| 正本に載せる内容                                | 状態                                        | Track | 載せ先                      |
| ----------------------------------------------- | ------------------------------------------- | ----- | --------------------------- |
| EV 駆動・8 券種                                 | **実装済み**                                | —     | `portfolio_simulator` / API |
| NO_BET（自信なきレースは買わない）              | **実装済み**（強化は A3）                   | A     | TOML                        |
| 控除率意識（長期的コスト）                      | 本番 EV 式に内包                            | —     | —                           |
| 生存 3 則（2–5% / skip / 回収率評価）           | 部分。bankroll % は間接的                   | A     | A1 (Kelly) / A2 (skip)      |
| 三派閥 → Zone レンズ                            | Vol.03 で再定義                             | A/B   | A4–A6                       |
| 買い方 5 型（流し・ボックス・フォーメーション） | MILP 点買いに代替。フォーメーションは後回し | —     | Open Q（§7.5）              |
| 3 シナリオ（鉄板/混戦/波乱）                    | Zone + レース性質で代替                     | C     | C7                          |

### 4.2 Vol.02 — The Operator's Manual

| 正本に載せる内容                         | 状態                                      | Track | 載せ先                       |
| ---------------------------------------- | ----------------------------------------- | ----- | ---------------------------- |
| チェックリスト I（レース特徴量）         | 部分（`pace_pressure`）。拡張は C3        | C     | `features.py`                |
| チェックリスト II（同時分布）            | API のみ PL。全面は B1                    | B     | `portfolio_simulator`        |
| チェックリスト III（KL × Zone）          | 未実装。soft は B4、hard は C5            | B → C |                              |
| チェックリスト IV（レース信頼度）        | NO_BET のみ。強化は A3                    | A     | TOML                         |
| チェックリスト V（¼ Kelly）              | コードあり本番 `fixed`。A1 で切替         | A     | TOML + `operations-guide.md` |
| チェックリスト VI（walk-forward α 検定） | **実装済み**                              | —     | 採用ゲート                   |
| ペース特徴量化                           | 部分。C3 で拡張                           | C     | `features.py`                |
| エントロピー軸馬                         | 未実装。C8 で検討                         | C     | 新モジュール                 |
| EV 券種選択                              | **実装済み**                              | —     | —                            |
| フォーメーション最適化                   | 後回し                                    | —     | Open Q（§7.5）               |
| レース skip strategy                     | A2 / A3                                   | A     | `portfolio_simulator`        |
| ¼ Kelly 資金規律                         | A1                                        | A     | TOML                         |
| Zone A/B/C 構造論                        | Vol.03 で深化                             | A/B   | A4–A6 / B4–B5                |
| σ 管理・破産確率                         | DD ゲートあり。bankroll ルール文書化は A9 | A     | `operations-guide.md`        |
| 暗黙知特徴量（EASY/MID/HARD）            | 部分。C3 で拡張                           | C     | `features.py`                |
| ensemble 処方箋                          | P5-1 進行中。C1/C2/C4                     | C     | `model.py`                   |

### 4.3 Vol.03 — The Zone Doctrine

| 正本に載せる内容                                | 状態                    | Track                     | 載せ先                    |
| ----------------------------------------------- | ----------------------- | ------------------------- | ------------------------- |
| Errata: Zone は戦場ではなくレンズ               | **未反映**。§6.1 で昇格 | A                         | `strategy-and-roadmap.md` |
| Zone A/B/C 再定義（参加者・情報・価格形成）     | 未反映                  | A                         | `strategy-and-roadmap.md` |
| signed KL + 解釈マトリクス                      | 未実装                  | B                         | B4 / B5                   |
| Protocol A（守り 25–35%、EV≥1.02）              | 未実装                  | A                         | A5 / A6                   |
| Protocol B（攻め 50–65%、EV≥1.15）              | 未実装                  | A                         | A5 / A6                   |
| Protocol C（夢枠 5–15%、EV≥1.30）               | 未実装                  | A                         | A5 / A6                   |
| 日次ポートフォリオ配分 30/55/10/5%              | 未実装                  | A                         | Optuna 制約               |
| レース性質別配分（G1/ハンデ/新馬 skip 等）      | 未実装                  | A（執行 skip）/ C（配分） | A2 / C7                   |
| 警戒シグナル 6 種                               | 未実装                  | A                         | A7                        |
| 実装フロー 6 step（予測→Zone→KL→EV→閾値→Kelly） | 未実装                  | A + B                     | 分割実装                  |

### 4.4 Vol.04 — The Integration Blueprint

| 正本に載せる内容  | 状態                        | Track | 載せ先                   |
| ----------------- | --------------------------- | ----- | ------------------------ |
| 3 トラック分割    | **本書で採用**              | —     | 本書                     |
| 12 週ロードマップ | **本書 §8 で拡張**          | —     | 本書                     |
| Optuna 制約注入   | **§5 で Vol.03 準拠に更新** | A     | `portfolio_optimizer.py` |
| Gate 1–3          | **§6 で拡張**               | —     | 本書                     |
| Open Q 6 項       | **§7 で引き継ぎ**           | —     | 本書                     |

---

## 5. Optuna 正本との和解

### 5.1 方針

Vol.1–3 の制約を `portfolio_optimizer.py` の目的関数にペナルティとして明示注入し、制約を満たした中での最良解を新正本とする。探索空間自体は広く保ち、ハード制約ではなくソフトペナルティでフィルタする。

### 5.2 注入する制約（Vol.03 準拠）

Vol.04 §04 の例は Vol.02 ベース（`w_quinella+w_trio≥0.4` 等）であった。以下を **Vol.03 の Zone Doctrine** に合わせて更新する。

```python
def objective_zone_aware(trial: optuna.Trial) -> float:
    params = _params_from_trial(trial, has_calibrators=has_calibrators)
    results = simulate_windows(window_to_path, params=params, ...)
    metrics_df = pd.DataFrame([...])
    base = _objective_value(metrics_df, ...)

    penalty = 0.0

    # C1: Zone B（人気4–8）の bet シェアが主力であること
    zone_b_share = _compute_zone_b_bet_share(results)
    if zone_b_share < 0.45:
        penalty += alpha_1 * (0.45 - zone_b_share)

    # C2: skip_rate — レース選別の規律
    avg_skip = float(metrics_df["skip_rate"].mean())
    if avg_skip < 0.30:
        penalty += alpha_2 * (0.30 - avg_skip)

    # C3: staking_mode — ¼ Kelly 推奨
    if params.staking_mode != "fractional_kelly":
        penalty += alpha_3

    # C4: Zone A/B/C 予算帯の逸脱
    zone_a_share = _compute_zone_a_bet_share(results)
    if zone_a_share < 0.20 or zone_a_share > 0.40:
        penalty += alpha_4

    # C5: 馬連 + 三連複の合計重み下限（Zone B 主力券種）
    mid_weight = params.w_quinella + params.w_trio
    if mid_weight < 0.25:
        penalty += alpha_5 * (0.25 - mid_weight)

    return base - penalty
```

### 5.3 ペナルティ係数の段階的強化

1. **Phase 0**: `α=0`（現行と同一。ベースライン計測）
2. **Phase 1**: `α=小`（Vol.03 寄りの解が拾える程度。候補リスト生成）
3. **Phase 2**: `α=大`（Vol.03 制約をほぼ強制。正本候補絞り込み）

各 Phase で新しい正本候補を **Shadow 評価** し、**Gate 1**（§6）を通過するか確認する。通らなければ α を戻す。

### 5.4 Zone シェアの算出（新規実装）

`simulate_windows` の結果チケットに `popularity` があるため、Zone 分類は次の要領で行う。

- Zone A: `popularity ∈ [1, 3]`
- Zone B: `popularity ∈ [4, 8]`
- Zone C: `popularity ≥ 9`

各 Zone の `bet_amount` 合計比率を `_compute_zone_{a,b}_bet_share` として算出する。

---

## 6. 三つのステージゲート（Vol.04 §06 を拡張）

各 Gate に **docs 更新を DoD（Definition of Done）として必須化** する。

### 6.1 Gate 1 — Track A 通過

#### 通過基準

- Shadow 4 週間の **ROI** が現行正本以上
- `max_dd` が現行正本以下
- L2a ゲート全券種 PASS
- `n_bets` 減少率 ≤ 40%
- 週次 P0 の `recommended_action` が `continue`
- bankroll 更新ルールが `operations-guide.md` に明文化済み

#### docs 更新（DoD）

- [ ] `strategy-and-roadmap.md` に **Zone Doctrine 節**を追加（Vol.03 Errata・Protocol A/B/C・日次配分の要約）
- [ ] `portfolio-budget.md` に Zone 別予算帯・Zone 別 EV 閾値を追記
- [ ] `optimization-design.md` に Optuna 制約注入の spec を追記
- [ ] `operations-guide.md` に bankroll 更新ルール・skip リスト・警戒シグナルを追記

#### Rollback 条件

いずれか 1 つでも未達 → `staking_mode=fixed` へ戻し、α 係数を半減して再 Optuna。研究レーンに戻す項目を 1 つ決める。

### 6.2 Gate 2 — Track B 通過

#### 通過基準

- Brier Score / ECE が現行より **15% 以上改善**
- 複勝 floor 張り付き比率 ≤ 5%
- PL 導入後の券種 EV 安定性（分散）が改善
- 計算時間 ≤ 現行 × 1.3
- Gate 1 の基準を維持

#### docs 更新（DoD）

- [ ] `optimization-design.md` に PL 券種 EV・signed KL の spec を追記
- [ ] `api-and-data-contract.md` に Zone ラベル・buy/warn/skip フィールドを追記
- [ ] `methodology-and-metrics.md` に ECE・Brier Score の正本基準を追記

#### Rollback 条件

ECE 改善 ≥ 15% を満たさず、かつ計算時間が × 1.5 超 → PL を API 専用に戻し、Portfolio 側は近似のまま維持。

### 6.3 Gate 3 — Track C 通過

#### 通過基準

- 新規 ablation で人気帯 loss が **A2 棄却を覆す** ROI 差（≥ 3%）
- race-level 特徴の SHAP 寄与 ≥ 既存 top-5 特徴
- Decision Shadow で false negative 率 ≤ 5%
- 全鎖 Walk-Forward が L2a 全段 PASS
- Gate 1, 2 の基準を維持

#### docs 更新（DoD）

- [ ] `layer1-decision-layer-spec.md` に Decision 本番配線仕様を追記
- [ ] `strategy-and-roadmap.md` に レース性質別配分・anchor/partner 設計を追記
- [ ] `feature-selection-protocol.md` に race-level 特徴・人気帯 loss の ablation 基準を追記

#### Rollback 条件

ablation 証跡が A2 棄却を覆さない、または Decision Shadow で false negative ≥ 10% → 該当項目を研究レーンに戻し、Layer1 は不変のまま。次の四半期で再評価。

---

## 7. Open Questions（Track A 開始前に合議で閉じる）

### 7.1 work/ vs docs/ の正本昇格

Vol.1–4 を採用するなら、`work/materials` の内容は `strategy-and-roadmap.md` / `optimization-design.md` へ明示的に昇格する必要がある。**Gate 通過のたびに昇格する**（§6 各 Gate の DoD）方針を本書で定めるが、最初の昇格範囲（Gate 1 での追記量）を事前合議すること。

### 7.2 仲裁者 — 数値 vs 思想

Optuna 正本（数値で勝つ）と Vol.1–3 設計（思想で正しい）が衝突した場合の最終判断者を決める。Vol.03 制約注入後、ペナルティ α を強めても新正本が現行を下回るなら、**数値を優先し、思想側の制約を緩和する**。ただし緩和判断の証跡を残すこと。

### 7.3 A2 棄却歴の上書き条件

Track C で `roi_proxy_weight` 等を再導入する場合、`feature-selection-protocol.md` §6 の新規 ablation 証跡基準を満たすこと。具体的には次を要求する。

- 棄却時と異なる設計（Zone 条件付き重み等）であること
- 2 窓以上で ROI 改善 ≥ 3% であること
- logloss が悪化しないこと

### 7.4 bankroll 更新ルール

¼ Kelly 本番化（A1）には `kelly_bankroll` の定期更新ルールが必要である。Gate 1 通過前に `operations-guide.md` へ明文化する。暫定案は次のとおりとする。

- **更新頻度**: 月次（月初に前月末残高で更新）
- **上限**: 初期値の 200%
- **下限**: 初期値の 50%（下回ったら全休検討）
- **反映方法**: `configs/portfolio/budget_profile_*.toml` の `kelly_bankroll` を書き換え + API 再起動

### 7.5 フォーメーション vs MILP

Vol.01 §02 のフォーメーション最適化と既存の top-K + MILP は別パラダイムである。本計画では **後回し**（Track C 以降）とし、**Track C 着手前に方針合議** を行う。暫定方針は **MILP を維持し、Formation は候補生成器としてのみ検討** とする。

### 7.6 馬単の Zone 位置づけ

Vol.03 の Protocol A/B/C に馬単（exacta）が明示されていない。現行 Optuna では `w_exacta` が最大（≈0.29）である。暫定方針として、馬単は **Protocol B（Zone B 主力）に分類し、制約 C5 の対象に含めない**（馬連 + 三連複の下限とは独立に最適化する）こととする。

### 7.7 中止判定の主体

Gate 1/2/3 で rollback が発動した時、該当項目を研究レーンに戻すか、取り込み自体を中止するかの判断は **週次 P0 と同じ合議体制** で行う。Gate 失敗が 2 連続したら計画全体を見直す。

---

## 8. ロードマップ（16 週）

Vol.04 の 12 週を、**docs 昇格タスクと Vol.03 項目の追加**により 16 週に拡張する。

### 8.1 Track A（W1–W8）

| 週     | タスク                                             | ID   | 成果物                   |
| ------ | -------------------------------------------------- | ---- | ------------------------ |
| W1     | ¼ Kelly Shadow 評価（`fractional_kelly` ablation） | A1   | ablation 結果 CSV        |
| W1     | skip リスト執行版（障害・新馬・未勝利 exclude）    | A2   | `portfolio_simulator` PR |
| W2     | Zone 別 EV 閾値の実装（`PortfolioParams` 拡張）    | A5   | `portfolio_simulator` PR |
| W2     | Zone A/B/C 予算帯の `PortfolioParams` 拡張         | A6   | `portfolio_simulator` PR |
| W3     | Optuna 制約注入（Phase 0: α=0 ベースライン）       | A8-0 | `portfolio_trials.csv`   |
| W3     | 警戒シグナル執行版                                 | A7   | `portfolio_simulator` PR |
| W4     | Optuna 制約注入（Phase 1: α=小）                   | A8-1 | `portfolio_trials.csv`   |
| W4     | bankroll 更新ルール文書化                          | A9   | `operations-guide.md` PR |
| W5–W8  | Shadow 運用（新正本 4 週）                         | —    | 週次 JSON × 4            |
| **W8** | **Gate 1 判定 + docs 昇格**                        | —    | §6.1 DoD チェック        |

### 8.2 Track B（W9–W12）

| 週      | タスク                                   | ID  | 成果物            |
| ------- | ---------------------------------------- | --- | ----------------- |
| W9      | PL → `portfolio_simulator` 移植          | B1  | PR                |
| W9      | 事後キャリブレーション検討               | B2  | ablation 結果     |
| W10     | 校正器 floor 対策                        | B3  | PR                |
| W10     | signed KL → soft weight 実装             | B4  | PR                |
| W11     | Zone 別ルールマッチング（buy/warn/skip） | B5  | PR                |
| W11     | `single_race_optimizer` 統一             | B6  | PR                |
| W12     | Optuna 再実行（A 正本 + B 改善）         | —   | 新 TOML           |
| **W12** | **Gate 2 判定 + docs 昇格**              | —   | §6.2 DoD チェック |

### 8.3 Track C（W13–W16+）

| 週      | タスク                                      | ID       | 成果物            |
| ------- | ------------------------------------------- | -------- | ----------------- |
| W9–W12  | race-level 特徴量（研究・並行）             | C3(研究) | 設計文書          |
| W9–W12  | 人気帯 loss ablation（研究・並行）          | C1(研究) | ablation 証跡     |
| W13     | race-level 特徴量 `features.py` 実装        | C3       | PR                |
| W14     | 人気帯 loss 本番候補（A2 棄却を越える設計） | C1       | PR                |
| W15     | Decision 配線（Shadow）                     | C5       | PR                |
| W16     | 全鎖 Walk-Forward + Optuna 再実行           | —        | 新 TOML           |
| **W16** | **Gate 3 判定 + docs 昇格**                 | —        | §6.3 DoD チェック |

**注意**: Track C は A + B の安定運用が前提であり、W13 以降の着手は **Gate 2 通過後** とする。研究レーン（W9–W12 並行）は実装着手ではなく設計・ablation 準備に限定する。C4（異質モデル）/ C6（学習 skip）/ C7（レース性質配分）/ C8（anchor/partner）は W16 以降の次フェーズとする。

---

## 9. 検証鎖のコスト見積もり

| ステップ                       | 対象 Track | 計算時間目安   |
| ------------------------------ | ---------- | -------------- |
| `profitability_runner`         | C のみ     | ≈16h           |
| `build_meta_dataset`           | B / C      | ≈4h            |
| `meta_model_runner`            | B / C      | ≈3h            |
| `portfolio_optimizer`          | A / B / C  | ≈6h × n_trials |
| `portfolio_simulator`          | A / B / C  | ≈2h            |
| `t2-8-l2a-gate-check`          | A / B / C  | ≈30min         |
| `run-weekly-pipeline` (Shadow) | A / B / C  | 4 週（待ち）   |
| `single_race` 回帰             | A / B / C  | ≈1h            |

- **Track A**: iv → viii のみ（計算 ≈10h + Shadow 4 週）
- **Track B**: ii → viii（計算 ≈15h + Shadow 4 週）
- **Track C**: 全鎖 i → viii（計算 ≈30h + Shadow 4 週以上）

Track C を 1 回回す時間で、Track A は 3 回 ablation できる。下流から積む合理性の数値的根拠である。

---

## 10. 優先度マトリクス（9 項目 + Vol.03 拡張）

| 項目                     | 技術難度 | 正本衝突 | 運用リスク | 総合 | Track           |
| ------------------------ | -------- | -------- | ---------- | ---- | --------------- |
| EV 駆動券種選択          | 1        | 1        | 1          | 0.00 | **完了**        |
| ¼ Kelly 本番化           | 3        | 4        | 4          | 0.67 | A               |
| skip リスト（執行版）    | 2        | 2        | 2          | 0.25 | A               |
| Zone 別 EV 閾値          | 3        | 3        | 3          | 0.50 | A               |
| Zone 予算帯              | 3        | 4        | 3          | 0.58 | A               |
| 警戒シグナル             | 2        | 2        | 2          | 0.25 | A               |
| Optuna 制約注入          | 4        | 5        | 3          | 0.75 | A               |
| レース特徴量（ペース等） | 3        | 2        | 2          | 0.33 | C（先行研究可） |
| PL → 券種 EV             | 5        | 3        | 3          | 0.67 | B               |
| signed KL + マトリクス   | 4        | 3        | 3          | 0.58 | B               |
| 事後キャリブレーション   | 3        | 3        | 2          | 0.42 | B               |
| Zone B / KL hard filter  | 5        | 5        | 3          | 0.83 | C               |
| 人気帯 weighted loss     | 5        | 5        | 4          | 0.92 | C               |
| Decision 配線            | 5        | 5        | 4          | 0.92 | C               |
| フォーメーション最適化   | 5        | 5        | 2          | 0.75 | **後回し**      |

---

## 11. 凍結項目

本計画のスコープ外として明示的に凍結する。

- 実ブローカ発注 API
- 調教タイム系特徴量（`strategy-and-roadmap.md` 凍結項目と同期）
- フォーメーション最適化の本番投入（Open Q §7.5 で方針未決定のため）
- `work/materials/*.html` ファイル自体の `docs/` 移動（昇格は内容の転記で行い、HTML は参照資料のまま保持する）

---

## 12. 成功判定

本計画の **全体完了** は、次の条件をすべて満たした状態とする。

1. Gate 1 / Gate 2 / Gate 3 がすべて通過済み
2. §6 各 Gate の DoD（docs 更新）がすべて完了
3. `best_portfolio_config.toml` が Vol.03 制約を内包した新正本に更新済み
4. `strategy-and-roadmap.md` に Zone Doctrine 節が追加済み
5. `operations-guide.md` に bankroll ルール・skip リスト・警戒シグナルが文書化済み
6. `work/materials` が `docs/` 正本から参照可能な状態（§6.1 DoD）

Gate 失敗が 2 連続した場合は §7.7 に従い計画全体を見直す。数値正本と思想が最終的に衝突する場合は §7.2 に従い **数値を優先し、思想側の制約を緩和する**。
