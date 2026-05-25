# 思想体系統合計画書 v2.0 — Vanguard Doctrine Integration Plan

## 0. 文書の目的・位置づけ

本書は `work/materials/` 配下の Vanguard 思想書 全 5 巻（`vanguard_doctrine_vol1_perception.html` 〜 `vanguard_doctrine_vol5_integration.html`、以下「Doctrine」）が定式化した思想体系を、現行 Vanguard システム（`docs/spec/` 配下の正本仕様と `src/vanguard/` のコード）へ段階的に統合するための作業計画書である。

Doctrine は思想素材集（Doctrine, Not a Plan）であり、本書は実装計画書である。Doctrine が「なぜそう動かすか」を残し、本書は「いつ・どこに・どの順序で・どの安全弁とともに動かすか」を残す。両者の責務は分離する。

### 0.1 本書の射程

本書が答える問いは次のとおりである。

1. **何を受け入れるか**: Doctrine が掲げる 16 思想項目のうち、現行 Vanguard が未実装ないし本番未配線で、採用に値する思想は何か。
2. **何を翻訳して受け入れるか**: Doctrine の語彙と現行 Vanguard の語彙が一致しないとき、どのレイヤで・どの順序で・どの安全弁とともに和解させるか。
3. **何を受け入れないか**: Doctrine が提示しても、現行のエンジニアリング証跡と矛盾するため棄却すべき主張、または Vanguard の不変条件に反するため拒絶すべき主張は何か。
4. **どのような順序で本番化するか**: 16 週ロードマップと検証鎖（仕様 → テスト → 実装 → WFwd → Shadow → ゲート → 合議 → 本番 → 事後評価）の各環をどう敷くか。Gate 前の複数時期リハーサルは §4.7 を正本とする。

### 0.2 本書と既存正本との関係

- **上位**: [`docs/guide/strategy-and-roadmap.md`](../../docs/guide/strategy-and-roadmap.md)（中長期方針の正本）
- **同位（参照先・更新トリガは §11.1）**: [`docs/spec/system-design.md`](../../docs/spec/system-design.md)・[`docs/spec/optimization-design.md`](../../docs/spec/optimization-design.md)・[`docs/spec/layer1-decision-layer-spec.md`](../../docs/spec/layer1-decision-layer-spec.md)・[`docs/spec/methodology-and-metrics.md`](../../docs/spec/methodology-and-metrics.md)・[`docs/spec/feature-selection-protocol.md`](../../docs/spec/feature-selection-protocol.md)・[`docs/spec/future-work-track.md`](../../docs/spec/future-work-track.md)
- **下位（駆動先）**: [`docs/guide/execution-backlog.md`](../../docs/guide/execution-backlog.md)（直近キュー）
- **入力資料**: [`work/materials/`](../materials/) 配下の Doctrine 全 5 巻

本書が決める「何をやらないか」は同位文書を縛り、本書が決める「いつ何をやるか」は下位文書のキューを駆動する。本書の改訂は同位文書の関連節と同期させる（§11 同期方針）。

### 0.3 統合の不変条件（Doctrine 由来）

Doctrine Vol.I §00 と Vol.V §00-a が掲げる 7 つの不変条件を、本書のすべての導入策が満たすべき設計原則として転記する。これらは合議でも緩めない（§8 で不変／可変境界を明示）。

| 原則                             | 内容                                                                                                                                            |
| -------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------- |
| **全体最適 ⊳ 単体最適の階層**    | Vol.V §00-a の根本原則。両者は「バランスをとるもの」ではなく明確な主従関係にある。全体最適（North Star・採用ゲート・停止条件）は上位の不変制約として単体最適（`single_race_opt` 内の馬券構成）を支配する。`single_race_opt` と `long_horizon` の 2 経路は同一の制約フレーム（EV ゲート・¼ Kelly・MILP 上限・ガードレール）を参照する。 |
| **Layer1 純粋契約の維持**        | `layer1_pure=true` 下の禁止列を増やしこそすれ、減らさない。市場由来列（オッズ・人気・インプライド・rank_ratio・signed KL）を Layer1 学習行列に直接混ぜない。 |
| **Decision 配線の段階主義**      | 本番 `decision_score_threshold > 0` の有効化は Shadow 評価＋採用ゲート＋合議でのみ行う。コードと契約は先行整備してよいが、本番ゲートは保守する。|
| **Optuna との和解は penalty で** | 思想由来の制約は「Optuna 探索空間の禁止」ではなく「目的関数への penalty 注入」として導入する。α=0 から段階的に引き上げる（上限 0.20）。         |
| **後方互換のフラグ既定**         | 新フィーチャは `*_enabled: bool = False` を既定とする。既存ランの数値が動かないことをリグレッションテストで確認してから既定値を変える。         |
| **既存採用ゲートを上書きしない** | `roi_proxy_corrected ≥ 1.00`・`max_drawdown ≥ -0.20`（複合は -0.30）・`n_bets ≥ 150` の三採用ゲートは緩めない方向にのみ変更可。                |
| **資料の比喩を定数化しない**     | 「5 年生存率 78/55/18%」「P(ruin) ∝ exp(-2μB/σ²)」のような説話的数値は思想を伝える比喩として読み、コードのハードコーディング定数にしない。      |

これら 7 原則に加え、本書は判断規律として以下の二つの「読み方フレーム」を全 Phase で参照する（受容地図の前提として §3.0 に詳述する）。

- **DD 4 視点フレーム（Vol.IV §02-a）**: ドローダウンを「深さ」「長さ」「回復速度」「閾値（設計値）」の四側面で評価する。`max_drawdown` 単体ではなく、回復時間・期間長も併読する。§9 ロールバック条件に展開する。
- **3 制約フレーム（Vol.IV §04-a）**: 単体最適化に至る前段に「質（入口）・量（資金）・時間（精神）」の三制約を置く。新規 Phase の前提条件は必ずこの 3 制約に照らして審査する。

## 1. 出典資料と統合の基本構図

### 1.1 入力資料

Doctrine 全 5 巻（`work/materials/` 配下）の構成は次のとおりである。

| 巻     | 題                                                       | 主担当領域                                                                                                | 本書での主な参照先                                                                              |
| ------ | -------------------------------------------------------- | --------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------- |
| Vol.I  | 認識編 (`vanguard_doctrine_vol1_perception.html`)        | 四つの基底原理・観察境界三層・四段論法・全巻共通の不変条件                                                | §2 四基底原理採点・§8 不変条件                                                                  |
| Vol.II | 計量編 (`vanguard_doctrine_vol2_metric.html`)            | rank_ratio・signed KL × Zone 6 マス・race_type 5 分類・10 暗黙知                                          | §5.2〜§5.10 各導入策の計量側根拠                                                                |
| Vol.III| 手段編 (`vanguard_doctrine_vol3_means.html`)             | 8 券種役割表・PAT 5 方式・NEGATIVE SELECTION 15 状況                                                      | §5.13・§5.15・§6 採用しない主張                                                                 |
| Vol.IV | 規律編 (`vanguard_doctrine_vol4_discipline.html`)        | ¼ Kelly・採用ゲート・検証鎖・時間軸規律・心理規律・思想ロールバック・**DD 4 視点**・**EV 選別**・**3 制約** | §5.1・§5.7・§5.11・§7 ロードマップ・§9 ロールバック・**§0.3 / §3.0 / §4.6 / §9.1（新規言及）**  |
| Vol.V  | 統合編 (`vanguard_doctrine_vol5_integration.html`)       | 16 思想項目受容地図・和解 4 パターン・責務分離・正本転記マトリクス・**階層構造**・**Operator UX**・**現在地** | §3 受容地図・§4 和解パターン・§11.5 転記マトリクス・**§0.3 / §2.5 / §3.0 / §5.16（新規言及）**  |

各巻は単独でも読めるが、本書は Vol.V §01 の「16 思想項目受容地図」と Vol.V §03 の「和解 4 パターン」を骨格として採用する。さらに Vol.V §00-a の「全体最適 ⊳ 単体最適の階層」を受容地図全体の前提として §3.0 に転載し、Vol.IV §02-a・§02-b・§04-a と Vol.V §06-a・§07-a を §3.0 / §5.16 / §9 に展開する。

**Vol.IV / Vol.V の新節（2026-05-25 追加）**:

| 新節          | 題                                | 本書への接続点                                                              |
| ------------- | --------------------------------- | --------------------------------------------------------------------------- |
| Vol.IV §02-a  | ドローダウンの 4 視点             | §0.3 補注・§3.0 / §9.1 ロールバック条件の DD 展開                           |
| Vol.IV §02-b  | 期待値による参加選別              | §3.1 #1 EV 駆動・#2 NO_BET 規律の根拠補強                                   |
| Vol.IV §04-a  | 3 つの制約：入口・量・時間        | §0.3 補注・§3.0 / §4.6 横断フレーム・全 Phase 前提条件                       |
| Vol.V §00-a   | 全体最適と単体最適の階層          | §0.3 不変条件 #1・§3.0 / §8.1 不変条件（2 経路統合）                         |
| Vol.V §06-a   | Operator UX Doctrine              | §3.1 #17・§5.16 P16 新規 Phase・§11.1 同期先 `webui-guide.md`                |
| Vol.V §07-a   | 現在地トレース（2026w18）         | §2.5 採点サマリ・§10 合議事項 #13 レビュー頻度・付随的に §3.2 サマリ         |

### 1.2 判定軸

各思想項目は Doctrine Vol.V §01 と同じ 4 区分で判定する。

| 受容区分           | 定義                                                                                       |
| ------------------ | ------------------------------------------------------------------------------------------ |
| 採用               | 実装あり・本番稼働済み。資料の主張がコード・本番設定で実現されている。                     |
| 翻訳採用           | 資料の意図を保ちつつ、Vanguard の語彙・構造に合わせて移植する。                            |
| 部分採用・未配線   | コードは存在するが本番未配線、または対象範囲が狭い。                                       |
| 不採用             | 採用しない。Vanguard の不変条件に反する、または資料側が自己撤回している。                  |

導入手順については Vol.V §03 の「和解の 4 パターン」を採る（§4 で詳述）。

### 1.3 本書の出発点

Doctrine の核となる主張は次の 1 文に集約される（Vol.I §00）。

> **思想の半分は既に受け入れている。もう半分はコードがあるが本番に届いていない。残る思想は翻訳を要する。**

すなわち本書は「資料を採用するか否か」ではなく、**「資料の思想と現行の数値正本を、どこで・どう・どの順序で和解させるか」**の計画書である。「採用するかどうか」を 0 / 1 で問うのではなく、和解の場（Optuna penalty / Decision 層 hard filter / 層別配置 / 採用ゲート）を選ぶ営みとして展開する。

## 2. 四基底原理 × 現行 Vanguard 採点

Doctrine Vol.I §01 が掲げる四つの基底原理に対して、現行 Vanguard を採点する。これは個別技法ではなく判断軸である。新しい特徴量・新しい券種・新しい採用基準を導入する判断は、すべてこの 4 軸のいずれかに照らして説明できなければならない。

### 2.1 Tenet ii — Racing is a Continuum（競馬は連続している）

| 項目     | 内容                                                                                                                                                                                                              |
| -------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **判定** | **達成**（4 原理のうち唯一）                                                                                                                                                                                      |
| 現状     | 単一 LightGBM が新馬から重賞まで全クラスを予測。`grade_ord`・`track_type`・`class_change`・血統 TE・`interval_days` でキャリア段階を特徴量化（`src/vanguard/analysis/features.py`）。クラス別モデル分割は不採用。 |
| 含意     | Doctrine §03（治療: 撤回済み）が誤診とした「Track D 新馬独立モジュール」を、現行 Vanguard は最初から採用していない。これは偶然か設計か。本書は **不変条件として明示的に守る**（§8.1）。                              |
| 留意     | 障害（`track_type=2`）は学習データに含めつつ、執行スコープから外す（学習＝連続体、執行＝範囲限定）。具体策は §5.6 race_type 5 分類で示す。                                                                        |

### 2.2 Tenet iii — Sigma Outweighs Alpha（σ は α より重い）

| 項目     | 内容                                                                                                                                                                                                                                                                                                                                                  |
| -------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **判定** | **設計達成・運用未達**                                                                                                                                                                                                                                                                                                                                |
| 現状     | ¼ Kelly コード（`portfolio_simulator._compute_kelly_bet_amount`・`kelly_fraction = 0.25`）・`odds_slippage_rate`・`grade_special`・MILP `type_cap`・連敗停止（手動）・DD ガード（採用ゲート `max_drawdown ≥ -0.20`）が σ 管理を志向している。しかし本番予算正本 `configs/portfolio/budget_profile_5000_180000.toml` は `staking_mode = "fixed"` で固定。 |
| 処方     | §5.1（P1 ¼ Kelly 本番起動）の段階移行（Shadow → ⅛ → ¼）で本番化する。**これが本書の最優先策**である。同時に §5.7（P7 連敗停止の自動化）で Vol.IV §01 の 5 重防御を完成させる。                                                                                                                                                                       |

### 2.3 Tenet i — The Market is Stratified（市場は均質ではない）

| 項目     | 内容                                                                                                                                                                                                                                                                                |
| -------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **判定** | **未達**                                                                                                                                                                                                                                                                            |
| 現状     | Layer1 は全馬・全クラスを単一関数で予測（これは Tenet ii として正しい）。Portfolio も人気帯別の解釈フィルタを持たない。`odds_rank_ratio`（オッズ percentile）は `features.py:685` にあるが、Layer1 純粋レーンでは禁止列。`ODDS_ZONES`（`backtest.py:23-27`）は研究用集計のみ。 |
| 処方     | §5.2（P2 Zone Doctrine）で `rank_ratio = popularity / n_horses` を Portfolio 解釈層に導入し、Zone 別 EV 閾値・bet_size スケーリングへ接続する。Layer1 純粋契約は **増やす方向にのみ更新**（`odds_rank_ratio` を禁止列に追加）。                                                       |

### 2.4 Tenet iv — Force a Duel of Doctrine and Data（思想と数値を戦わせる）

| 項目     | 内容                                                                                                                                                                                                                                                                                                                                            |
| -------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **判定** | **未達**                                                                                                                                                                                                                                                                                                                                        |
| 現状     | `portfolio_optimizer._objective_value`（`portfolio_optimizer.py:149-166`）は `roi - λ_dd · dd_penalty + μ_sharpe · sharpe - ν_turnover · turnover - bets_penalty` を最大化するのみ。思想由来制約（券種重み下限／上限・Zone share・staking 規律・signed KL ペナルティ）は探索空間に注入されていない。現行 `best_portfolio_config.toml` は事後的整合のみ。 |
| 処方     | §5.4（P4 Optuna penalty 注入）で Vol.II §02・Vol.V §03 の penalty 構造を `_objective_value` に段階注入する。α=0（Baseline）→ 0.05（Soft）→ 0.10（Firm）→ 0.20（Hard）。現行値は Soft 範囲内のため Baseline → Soft は実質ノーリスク。                                                                                                                |

### 2.5 採点サマリ

| Tenet | 内容            | 判定               | 主たる処方           |
| ----- | --------------- | ------------------ | -------------------- |
| i     | 階層化          | **未達**           | §5.2 Zone Doctrine   |
| ii    | 連続性          | **達成**           | §8.1 不変条件として保護 |
| iii   | σ > α           | **設計達成・運用未達** | §5.1 ¼ Kelly 本番起動・§5.7 連敗停止自動化 |
| iv    | 思想 ⇔ 数値      | **未達**           | §5.4 Optuna penalty 注入 |

**結論**: 1 つだけ達成、1 つは設計あり・運用なし、2 つは未達。Doctrine の「思想の半分は実装されている」という診断は、現状認識として正確である。

#### 現在地トレース — 2026w18 スナップショット（Vol.V §07-a）

直近の実測値は次のとおりであり、Tenet iii・iv の処方が運用層で機能しはじめている兆候を示している。

| 指標                       | 値        | 採用ゲート閾値           | 判定                   |
| -------------------------- | --------- | ------------------------ | ---------------------- |
| `roi_proxy_corrected`      | **1.2544** | `≥ 1.00`                 | **PASS**               |
| `max_drawdown`             | **−0.011** | `≥ −0.20`（複合 `≥ −0.30`） | **PASS**               |
| `n_bets`                   | **152**   | `≥ 150`                  | **PASS**               |
| 推奨アクション             | **shrink** | （ガードレールが規律として発火中） | **CAUTION（異常ではない）** |

shrink はガードレールが機能している証拠であり、Vol.IV §02-a の DD 4 視点で読めば「深さ・長さ・回復時間とも閾値内、ただしフェーズ状態としては縮退中」と解釈する。`w12 / w13` 的中ゼロ週で補正係数 NaN を「補正対象外・前週暗黙適用禁止」と明文化した運用判断は、本書 §0.3「資料の比喩を定数化しない」の正しい運用例である。本スナップショットは §10 合議事項 #13（現在地トレースのレビュー頻度）と §11.2 証跡配置を通じて四半期合議で更新する。

## 3. 思想項目の受容地図

Doctrine Vol.V §01 が示す 16 思想項目の受容地図を、本書の判定軸で再採点する。第 16 項目「機会損失の意図的受容」は Vol.IV §03 で初めて言語化された追補項目である。第 17 項目「Operator UX Doctrine」は Vol.V §06-a で言語化された追補項目であり、本書もそれを受け継ぐ。

受容地図の前段として、Vol.V §00-a / Vol.IV §02-a / §04-a が定める **3 つの読み方フレーム**を §3.0 に転載する。これらは「思想項目」というよりも、地図そのものを支配するメタ原則であり、§0.3 不変条件と §4 和解パターンに横断的に作用する。

### 3.0 受容地図の前提 — 三つのメタ原則

#### 3.0.1 全体最適 ⊳ 単体最適の階層（Vol.V §00-a）

両者は「バランスをとるもの」ではない。明確な主従・階層関係にある。本書のすべての導入策はこの階層関係を前提とする。

```text
全体最適（上位・不変） — North Star / 採用ゲート / 停止条件
   ├─ 参加レースの選別（質）              — EV ゲート / NO_BET 規律
   ├─ 賭け金の配分（量）                  — ¼ Kelly / MILP 上限
   └─ 単体最適（下位・可変）              — single_race_opt 内の馬券構成
```

`single_race_opt` と `long_horizon` の 2 経路は**同一の制約フレーム**（EV ゲート・¼ Kelly・MILP 上限・ガードレール）を参照しなければならない。2 経路の制約フレーム参照は §8.1 不変条件として明示する。

#### 3.0.2 3 制約フレーム — 入口・量・時間（Vol.IV §04-a）

単体最適化に至る前段に、三つの制約を置く。新規 Phase の前提条件は必ずこの 3 制約に照らして審査する。

| 制約         | 観点                                                                 | Vanguard 上の具現                                                  |
| ------------ | -------------------------------------------------------------------- | ------------------------------------------------------------------ |
| ① 質（入口） | 分析の市場オッズに対する優位性・得意条件への合致・不確定要素の許容範囲 | EV ゲート（`no_bet.min_race_ev`）／ Zone 別 EV 閾値（§5.2）        |
| ② 量（資金） | 総資金からの逆算・最悪連敗シナリオで退場しない設計                   | ¼ Kelly（§5.1）／ MILP `type_cap`（§5.4）／ DD ガードレール（§9）  |
| ③ 時間（精神）| 深く分析できるレース数の上限・精神的疲弊による判断精度低下の防止     | 三段トリアージ（§5.12）／ doctrine_alignment 週次レポート（§5.13）|

①②③ をすべて通過したレースだけが、単体最適の土俵に上がれる。Vol.IV §04-a の精神的疲弊（観点 ③）は本書ではこれまで明示されていなかった論点であり、§5.12 三段トリアージ・§10 合議事項 #11 を経由して運用責任者教育に組み込む。

#### 3.0.3 DD 4 視点フレーム（Vol.IV §02-a）

ドローダウンは「全体最適の評価指標」であり、単体最適には意味がない。本書はこれまで `max_drawdown` 単体での評価に偏っていたため、Vol.IV §02-a に従い四つの視点で読み替える。

| 視点         | 内容                                                       | 本書の参照点                                          |
| ------------ | ---------------------------------------------------------- | ----------------------------------------------------- |
| 深さ         | 最大ドローダウン（`max_drawdown`）                          | §0.3 不変条件・§9.1 ロールバック条件                   |
| 長さ         | DD 期間（連続して水面下にいる週数）                         | §9.1 ロールバック条件（追加）・§5.13 週次レポート     |
| 回復速度     | 回復までの時間（高値更新までの週数）                        | §9.1 ロールバック条件（追加）・§5.13 週次レポート     |
| 閾値（設計値）| 設計段階で決める耐久限界（`max_drawdown` 単券種 −0.20・複合 −0.30） | §0.3 不変条件・§8.2 可変条件（緩める方向は不可）       |

`max_drawdown` 単体ではなく、長さと回復速度を併読する。§9 思想ロールバックには 4 視点ベースの判定条件を §9.1 に展開する。

### 3.1 受容地図

| #  | 思想項目                                          | 出典                  | 受容             | 採否           | 本書の処方                                                                                              |
| -- | ------------------------------------------------- | --------------------- | ---------------- | -------------- | ------------------------------------------------------------------------------------------------------- |
| 1  | EV 駆動の意思決定                                 | 全巻                  | 採用             | 維持           | 既に運用中。§5.13 で Zone 別 EV ハードルに発展。                                                       |
| 2  | NO_BET 規律                                       | Vol.IV §03            | 採用             | 維持           | `no_bet.min_race_ev` 等で運用中。§5.12 で「待ち」哲学を週次レポートに装置化。                            |
| 3  | ¼ Kelly                                           | Vol.IV §01            | 部分採用・未配線 | **採用**（P1） | 本番 `staking_mode=fixed`。§5.1 で Shadow → ⅛ → ¼ の段階移行。                                          |
| 4  | 採用ゲート（ROI/DD/n_bets）                       | 全巻＋既存運用        | 採用             | 維持・強化     | 運用中。§8.2 で「緩めない方向のみ可変」として正本化。                                                  |
| 5  | Tenet ii 連続性原理                               | Vol.I §02             | 採用             | **保護**       | 達成済み。§8.1 で不変条件として明示。                                                                  |
| 6  | 8 券種同時最適化                                  | Vol.III §01           | 採用             | 維持・強化     | 運用中（`frame_quinella` 含む 8 BetType）。§5.4 Optuna penalty で配分上下限を規律化。                  |
| 7  | Layer1 / Decision 責務分離                        | Vol.V §04             | 部分採用・未配線 | **採用**（P5） | 契約あり、本番 `decision_score_threshold = 0`。§5.5 で 3 段階配線。                                    |
| 8  | Zone Doctrine（rank_ratio）                       | Vol.II §02            | 翻訳採用         | **採用**（P2） | `odds_rank_ratio` あり、`rank_ratio = popularity / n_horses` 未実装。§5.2 で計量化。                   |
| 9  | signed KL × Zone 6 マス                           | Vol.II §03            | 翻訳採用         | **採用**（P3） | 完全に新規導入。§5.3 で `kl_zone_multiplier` を Portfolio EV に注入。                                  |
| 10 | race_type 5 分類                                  | Vol.II §04            | 翻訳採用         | **採用**（P6） | `grade_special` あり、race_type 5 分類は未。§5.6 で三段スコープ構造（参戦/監視/除外）を実装。           |
| 11 | 10 暗黙知特徴量                                   | Vol.II §07            | 翻訳採用         | **採用**（P8） | 9 種は Layer1、1 種（`odds_flow_signed`）は Decision のみ。§5.8 で段階導入。                            |
| 12 | 敗因タクソノミー 6 値                             | Vol.II §05            | 翻訳採用         | **採用**（P10）| 全くの新規。§5.10 で `prev_loss_*` 列を 6 値で計量化、Layer1 学習可。                                  |
| 13 | Optuna penalty 注入                               | Vol.II §02・Vol.V §03 | 翻訳採用         | **採用**（P4） | α=0 既定で導入。§5.4 で `doctrine_penalty` を `_objective_value` に組み込む。                          |
| 14 | Track A/B/C 命名                                  | Doctrine 旧版         | 不採用（命名）   | 棄却           | Vanguard の Stage1 / Meta / Portfolio 命名を採用。§11.4 翻訳辞書を維持。                               |
| 15 | Track D（新馬独立モジュール）                     | Doctrine 旧版（撤回） | 不採用           | 棄却           | Tenet ii に反する。資料側も §03 で自己撤回済み。§6.1 で再確認。                                        |
| 16 | 機会損失の意図的受容                              | Vol.IV §03（追補）    | 採用             | **明示化**     | 「全機会を拾う」と「エッジを保つ」のトレードオフで後者を選ぶ。§5.12 三段トリアージで装置化。           |
| 17 | Operator UX Doctrine                              | Vol.V §06-a（追補）   | 翻訳採用         | **採用**（P16）| 戦術の見た目・戦略の中身。3 層 UX（User / System / Output）と理由ラベル開示。§5.16 で段階導入。       |

### 3.2 サマリ

- **採用（既に実装・運用中）**: 6 項目（#1, #2, #4, #5, #6, #16）
- **翻訳採用（資料の意図を Vanguard 語彙に移植）**: 7 項目（#8, #9, #10, #11, #12, #13, **#17**）
- **部分採用・未配線（コードあり、本番起動が次の一手）**: 2 項目（#3, #7）
- **不採用**: 2 項目（#14 命名のみ・中身は Vanguard 名で採用 / #15 撤回済み）

完全に新規導入が必要なのは #9 signed KL × Zone 6 マスと #17 Operator UX Doctrine の二つのみであり、それ以外は「実装はあるが本番に届いていない／別設計で達成している／一部のみ実装」のいずれかである。**「資料を採用するか否か」ではなく「どこで・どう和解させるか」の問題**である。なお #17 はバックエンドのみならず `frontend/` と `docs/spec/webui-guide.md` の同時更新を要する初の受容項目である（§11.1 同期方針を参照）。

## 4. 和解の 4 パターン

Doctrine Vol.V §03 が示す 4 つの和解パターンは、本書のすべての導入策が選ぶべき設計パターンである。各導入策（§5）は必ず以下のいずれか（または組み合わせ）を採る。

### 4.1 Pattern 01 — Optuna penalty 注入

**使い所**: 思想由来の制約を、数値正本（Optuna）に挑戦させる場合。

**構造**: `final_score_with_penalty = final_score - α · doctrine_penalty`

**典型例**:

- Zone 配分制約（zone_share_min / max）
- 複勝下限・連系下限・三連単上限
- signed KL Cell ペナルティ

**α 規律**: 0（既定）→ 0.05（Soft）→ 0.10（Firm）→ 0.20（Hard 上限）。上限 0.20 を超えない（Doctrine Vol.II §02）。

### 4.2 Pattern 02 — Decision 層 hard filter

**使い所**: 執行段階で「絶対に買わない」という規律。

**構造**: `Decision.veto(ticket) -> bool`

**典型例**:

- `race_type=SKIP` のレース（障害・地方交流）
- signed KL Cell C− SPURIOUS
- 連敗停止トリガ発火中
- 15 状況除外項目（装置化可能なもの）

**規律**: フラグ既定 OFF。Shadow → 採用ゲート確認 → 合議 → ON。

### 4.3 Pattern 03 — 層別の特徴量配置

**使い所**: Layer1 純粋契約と暗黙知（および市場由来量）の両立。

**構造**: `L1 pure features ⊕ Decision-only features`

**典型例**:

- 暗黙知 10 のうち 9 種は Layer1 学習可、1 種（`odds_flow_signed`）は Decision のみ
- `rank_ratio` は Layer1 禁止、Portfolio 解釈で参照
- signed KL は Layer1 禁止、Portfolio・Decision で参照

**規律**: Layer1 純粋契約の禁止列を増やすことはあれど減らさない。

### 4.4 Pattern 04 — 採用ゲート＋検証鎖

**使い所**: 新規導入を、思想と数値の両方が満たすことを保証する場合。

**構造（検証鎖の標準長 / Vol.IV §05）**:

```
仕様 → テスト → 実装 → walk-forward → Shadow → 採用ゲート → 合議 → 本番 → 事後評価
```

**典型例**:

- 新規モデル（P5-1 異種モデル ensemble）
- 新規特徴量（§5.8 暗黙知 10）
- 新規 Optuna 制約（§5.4 doctrine_penalty）
- 思想ロールバック（§9）

**規律**: 鎖を短絡しない。緩めない（採用ゲート）。Gate 前の頑健性確認は §4.7 の複数時期検証方針に従う。

### 4.5 各導入策のパターン適用表

| 導入策                                | パターン       | 理由                                                                       |
| ------------------------------------- | -------------- | -------------------------------------------------------------------------- |
| §5.1 P1 ¼ Kelly 本番起動              | Pattern 04     | 採用ゲート＋検証鎖。Shadow → 合議 → 切替。                                 |
| §5.2 P2 Zone Doctrine（rank_ratio）   | Pattern 01 + 03| penalty 注入（zone_share 制約）＋ 層別配置（Layer1 禁止列に追加）。       |
| §5.3 P3 signed KL × Zone 6 マス       | Pattern 01 + 03| penalty 注入（Cell ペナルティ）＋ Decision 層でも読む。                    |
| §5.4 P4 Optuna penalty 注入           | Pattern 01     | 思想 → 数値の決闘場の中心装置。                                            |
| §5.5 P5 Decision 層段階配線           | Pattern 02 + 04| hard filter＋採用ゲート。`decision_score_threshold > 0` への移行。         |
| §5.6 P6 race_type 5 分類              | Pattern 02 + 03| hard filter（SKIP）＋層別配置（学習可・執行不可）。                       |
| §5.7 P7 連敗停止の自動化              | Pattern 02 + 04| Decision 層 hard filter＋採用ゲートで Shadow 確認。                       |
| §5.8 P8 暗黙知 10 特徴量              | Pattern 03 + 04| 層別配置（9 種 Layer1、1 種 Decision のみ）＋採用ゲート。                  |
| §5.9 P9 race-meta 層                  | Pattern 03     | 層別配置（per-race 予測は Layer1 入力ではなく独立層）。                   |
| §5.10 P10 敗因タクソノミー 6 値       | Pattern 03 + 04| Layer1 学習可＋採用ゲートで Decision での読み確認。                       |
| §5.11 P11 Pre-Off 情報チャネル        | Pattern 02 + 03| Decision 層のみが読む＋層別配置（市場由来量は Layer1 入力にしない）。     |
| §5.12 P12 三段トリアージ・NO_BET 透明化| Pattern 02     | Decision 層が「待ち」を制度化。                                            |
| §5.13 P13 doctrine_alignment 週次レポート| Pattern 04   | 監視のみ（数値に影響しない）。採用ゲート確認の補助。                       |
| §5.14 P14 PL Portfolio 移植           | Pattern 04     | 計算時間制約付きの段階導入。                                              |
| §5.15 P15 PAT 5 方式翻訳              | Pattern 04     | 凍結項目（実発注 API）解凍まで保留。                                       |
| §5.16 P16 Operator UX Doctrine        | Pattern 02 + 04| Decision 層 hard filter の理由ラベル開示＋採用ゲート（UI 採用判定）。      |

### 4.6 横断フレーム — 3 制約（Vol.IV §04-a）

§4.1〜§4.4 の四つの和解パターンとは別軸で、本書は Vol.IV §04-a の **3 制約フレーム（質・量・時間）** を全 Phase に横断的に適用する。これはパターンではなく審査フレームであり、各 Phase 着手前に必ず以下を確認する。

| 制約         | 各 Phase の着手前審査項目                                                                       |
| ------------ | ---------------------------------------------------------------------------------------------- |
| ① 質（入口） | 当該 Phase が触れる EV ゲート・採用ゲート・Layer1 純粋契約を緩める方向にしていないか            |
| ② 量（資金） | ¼ Kelly・MILP 上限・DD ガードレールの 5 重防御を毀損しないか                                    |
| ③ 時間（精神）| 運用負荷・週次運用工数・合議負荷を増やしていないか（増やすなら §5.13 doctrine_alignment で監視）|

3 制約のいずれかが不合格の場合は、当該 Phase の着手を保留し §10 合議事項として扱う。これは特定の和解パターンに紐づかないため、runbook の各 Phase「前提・依存」節に「**3 制約 PASS**」項目として明記する。

### 4.7 複数時期検証方針（Gate 前リハーサルと forward 正式判定）

§4.4 の検証鎖において、**単一の連続4週ブロックだけ**ではレジーム偏り（開催密度・相場・連敗パターン・補正係数 NaN 週）を見逃しうる。本書は **2 層の週次検証** を一般方針として採用する。

#### 4.7.1 2 層の役割分離

| 層 | 名称 | 目的 | 週の取り方 | Gate 正式条件との関係 |
| -- | ---- | ---- | ---------- | --------------------- |
| **A** | **forward 正式判定** | 本番採用・Gate 通過の可否 | **新週到達後**の **連続4週**（checklist §3 各 Gate） | **Gate 通過の正本** |
| **B** | **複数時期リハーサル** | 実装・パラメータの頑健性確認 | **過去週 replay**（非連続・複数ストラタ可） | **Gate の代わりにはならない** |

**規律**:

- 層 B で PASS しても層 A を省略しない。
- 層 B の結果を Gate 正式 evidence に混在させない（§11.2 の証跡命名を厳守）。
- 層 B は `execution-backlog.md` の「新週以外の検証」および `operations-guide.md` §3.6 の多週 shadow 監査と整合する。

#### 4.7.2 推奨ストラタ（過去週 replay）

利用可能データの範囲内で、**最低3ストラタ** に分けて replay する。標準レンジは `operations-guide.md` §3.6 の **2026w06〜w14（9週）** を正本とし、それより前（例: w04）はメタ walk-forward 窓の都合で 0 件停止しうるため除外する。

| ストラタ | 例（参考） | 主な確認 |
| -------- | ---------- | -------- |
| **早期** | w06〜w08 | 装置スモーク（JSON スキーマ・列付与・リグレッション 0） |
| **中期** | w10〜w13 | Gate 同型の **連続4週** 集計（P1 Shadow 差分・P13 連続2週出力） |
| **後期** | 直近完了週帯（例: w18〜w20） | 直近レジームでの再現・auto-halt 履歴累積 |

各 Gate 着手前に、当該 Phase に関係するストラタを **すべて** 実行する。1 ストラタのみの PASS では Gate 前 GO 判断としない。

#### 4.7.3 Phase 別の複数時期確認項目

| Phase | 単一4週の弱点 | 複数時期で追加確認するもの |
| ----- | ------------- | -------------------------- |
| P1 | 1 レジームで ±5% 内に偶然収まる | 各ストラタの ROI / DD / n_bets 差分分布 |
| P7 | 発火週を含まない | 悪化週（連敗多）と正常週の両方で precheck JSON |
| P2 / P13 | zone 配分が 1 パターン | 早期 / 後期で `zone_share`・anchor 内外比率 |
| P3 / P4 | 1 窓への過適合 | OOF 2 窓 + 過去週 portfolio replay |
| P5 | false negative の見逃し | Shadow 週を G1 週・通常週に分散 |

#### 4.7.4 実行経路（技術的正本）

| 経路 | 用途 | 正本 |
| ---- | ---- | ---- |
| 単体 / 結合テスト | 境界値・リグレッション | `uv run task quality:backend` |
| walk-forward / OOF | Layer1・Optuna・zone 分布 | Plan 各 Phase の WFwd 節 |
| `--portfolio-audit-only` | Doctrine 装置の週次 replay（軽量） | `runbook` §0.8 |
| 多週 shadow バッチ | primary / shadow 比較（`progress.json` 非更新可） | `operations-guide.md` §3.6.1 |
| フル週次パイプライン | forward 正式判定（層 A） | `operations-guide.md` §3 |

**規律**: 層 B の replay では **`progress.json` 本番正本を上書きしない**。別 `--comparison-output-dir` または `--no-sync-run-meta` を用いる（runbook §0.8.2）。

#### 4.7.5 オフシーズン・サンプル不足

roadmap §6.3 に従い、開催が薄い期間は Gate 判定を保留できる。Shadow 評価期間がオフシーズンを跨ぐ場合は **4 週 → 6 週** に延長する。層 B のストラタ数は維持し、各ストラタ内の週数を増やしてサンプルを確保する。

## 5. 採用導入策（モジュール別・具体策）

本節は §3 受容地図で「採用」と判定した項目について、モジュール配置・スキーマ拡張・タスク分解レベルの具体策を示す。

各導入策は §0.3 の不変条件を満たす。コード位置の指示は現時点のリポジトリ構造に基づく（変更されうるため、「役割」を残し、ファイル名は変動可能と明記する）。

### 5.1 P1 — ¼ Kelly 本番活性化

**狙い**: Tenet iii の本番達成。σ 管理の運用化（Vol.IV §01）。**本書の最優先策**。

#### 5.1.1 現状

- コード: `portfolio_simulator._compute_kelly_bet_amount`（`portfolio_simulator.py:1049-1058`）に実装あり。`kelly_fraction = 0.25` 既定。
- 設定: `PortfolioParams.staking_mode = "fixed"` が既定（`portfolio_simulator.py:182`）。
- 本番 TOML: `configs/portfolio/budget_profile_5000_180000.toml` で `staking_mode = "fixed"`・`kelly_bankroll = 857000`・`kelly_max_bet_per_ticket = 5000`。
- 結論: コードと値はそろっている。**`staking_mode = "fractional_kelly"` への切替のみ未達**。

#### 5.1.2 段階移行（Vol.IV §01）

| Phase                   | 設定                                                                              | 判定基準                                                          |
| ----------------------- | --------------------------------------------------------------------------------- | ----------------------------------------------------------------- |
| **Shadow** (W1–W2)      | 本番 `fixed` のまま、Shadow で `fractional_kelly` / `kelly_fraction=0.25` を同時実行 | Shadow ROI が本番 ROI と ±5% 内・`max_dd` が本番以下              |
| **本番半移行** (W3)     | 本番 `staking_mode=fractional_kelly`、`kelly_fraction=0.125`（⅛ Kelly）            | 4 週連続で採用ゲート PASS、`max_drawdown >= -0.20`（複合は -0.30） |
| **本番フル** (W4–)      | `kelly_fraction=0.25` で本番固定                                                  | 採用ゲート PASS 継続。Rollback 条件: ROI < 1.00 が 2 週連続       |

#### 5.1.3 連敗停止の自動化と連動（→ §5.7）

¼ Kelly 本番起動と同時に、Vol.IV §01 の auto-halt トリガを Decision 層に追加する。本書は両者を **同一 PR セット** として扱う（片方だけ動かさない）。

#### 5.1.4 バンクロール更新ルール（Vol.IV §01 / Vol.04 旧 §08 Q04 への明示回答）

| 項目     | 規則                                                                                                                |
| -------- | ------------------------------------------------------------------------------------------------------------------- |
| 更新粒度 | 月初（毎月初週、前月確定 P&L を反映）。週次運用との接続点は `operations-guide.md` §X に正本化（§11.1 同期）。       |
| 増えた場合 | 前月末純資金が `kelly_bankroll` を上回ったら、その差分を **50%** だけ反映する（過熱防止）。                         |
| 減った場合 | 前月末純資金が `kelly_bankroll` を下回ったら、**100%** を反映する（保守的）。                                       |
| 固定下限 | `kelly_bankroll >= minimum_kelly_bankroll`（初期 × 0.5）を割ったら `staking_mode=fixed` へ自動フォールバック＋halt。 |
| 記録     | `artifacts/monitoring/bankroll_log.jsonl` に月次更新ログ                                                            |

### 5.2 P2 — Zone Doctrine（rank_ratio）の薄い導入

**狙い**: Tenet i の達成。Layer1 純粋契約を一切壊さず、Portfolio 解釈層だけで Zone レンズを効かせる（Vol.II §02）。

#### 5.2.1 モジュール配置

- `src/vanguard/analysis/zone.py`（新規・純粋関数モジュール）
- `src/vanguard/analysis/portfolio_simulator.py`（候補生成後・MILP 前で `zone` 列を付与）
- `src/vanguard/services/prediction_service.py`（API 候補にも同関数を共有）

#### 5.2.2 関数シグネチャ

```python
# src/vanguard/analysis/zone.py
from typing import Literal

ZoneLabel = Literal["A", "B", "C"]

ZONE_THRESHOLD_A: float = 0.25
ZONE_THRESHOLD_B: float = 0.60


def compute_rank_ratio(popularity: int, n_horses: int) -> float:
    """Vol.II §02 の rank_ratio を計算する.

    popularity は 1 始まり（1 が単勝最人気）。除外馬を除いた出走頭数で除す。
    """
    if n_horses <= 0:
        raise ValueError("n_horses must be positive")
    if popularity < 1 or popularity > n_horses:
        raise ValueError("popularity out of range")
    return popularity / n_horses


def zone_of(rank_ratio: float) -> ZoneLabel:
    if rank_ratio <= ZONE_THRESHOLD_A:
        return "A"
    if rank_ratio <= ZONE_THRESHOLD_B:
        return "B"
    return "C"
```

**閾値の根拠**: Vol.II §02 の思想値 0.25 / 0.60。合議で動かしうるが Optuna に投げない。

#### 5.2.3 Layer1 純粋契約の更新

`rank_ratio` は popularity 由来であり市場由来量である。`configs/layer1_pure/banned_feature_columns.json` の `exact` に `rank_ratio` を追加する（既に含まれる `odds_rank_ratio` と並ぶ）。

#### 5.2.4 PortfolioParams の後方互換拡張（既定無効）

```python
# 追加フィールド（すべて _enabled=False 既定で、現行の数値挙動を変えない）
zone_filter_enabled: bool = False
zone_min_ev_a: float = 1.05  # Doctrine Vol.II §01 思想値 (本命党スタンス)
zone_min_ev_b: float = 1.10  # 中穴党スタンス
zone_min_ev_c: float = 1.30  # 穴党スタンス
zone_share_min: dict[str, float] = Field(default_factory=lambda: {"A": 0.10, "B": 0.30, "C": 0.00})
zone_share_max: dict[str, float] = Field(default_factory=lambda: {"A": 0.40, "B": 0.70, "C": 0.20})
```

`zone_share_min["A"] = 0.10` 等は Vol.II §02 の参考値。具体値は合議で動かす（§10 合議事項 #2）。

#### 5.2.5 タスク

| #   | 期間 | 内容                                                                                         |
| --- | ---- | -------------------------------------------------------------------------------------------- |
| 1   | 1 日 | `zone.py` + 単体テスト（rank_ratio 境界・8 頭立て・18 頭立てケース）                         |
| 2   | 1 日 | `configs/layer1_pure/banned_feature_columns.json` に `rank_ratio` 追加・WFwd で Layer1 数値不変を確認 |
| 3   | 1 日 | Portfolio simulator に `zone` 列付与＋週次レポート（`mvp_weekly/zone_share.json`）           |
| 4   | 3 日 | 過去 walk-forward で zone_share 分布を可視化（structlog 集計）                                |
| 5   | 2 日 | `zone_filter_enabled=False` のまま現行 ROI／DD と差分 0 を確認（リグレッションテスト）       |
| 6   | 1 日 | 本番リリース（観測専用フェーズ。`zone_filter_enabled` 既定 False）                            |

### 5.3 P3 — signed KL × Zone 6 マスの Portfolio 注入

**狙い**: Vol.II §03 の中心装置。3 Zone × 2 符号 = 6 マスのそれぞれに、解釈・EV 倍率・執行方針を割り当てる。完全に新規導入。

#### 5.3.1 計算式と 6 マスマトリクス

```python
# src/vanguard/analysis/zone.py（続き）
import math


def implied_probability(odds: float, others_odds: list[float] | None = None) -> float:
    """市場 implied probability。控除率は近似的に正規化で吸収する.

    others_odds が与えられた場合は同一レース内で合計 1.0 に正規化する。
    """
    if odds <= 0:
        raise ValueError("odds must be positive")
    raw = 1.0 / odds
    if not others_odds:
        return raw
    total = sum(1.0 / o for o in [odds, *others_odds] if o > 0)
    return raw / total if total > 0 else raw


def signed_kl(p_pred: float, p_implied: float, eps: float = 1e-6) -> float:
    """Vol.II §03 の signed KL.

    符号: p_pred > p_implied → > 0（モデルが過小評価と判定）。
    絶対値: log(p/q) × |p - q| の積で、馬単位の量として近似する。
    """
    p = max(min(p_pred, 1 - eps), eps)
    q = max(min(p_implied, 1 - eps), eps)
    return math.log(p / q) * abs(p - q)


def kl_zone_multiplier(
    zone: ZoneLabel,
    signed_kl_value: float,
    *,
    theta_high: float = 0.10,
    gamma: float = 2.0,
) -> float:
    """6 マスごとの EV 倍率関数（Vol.II §03）.

    A+ TRUST_MARKET ×1.00 / A− SKIP_FAVORITE ×0.00
    B+ BUY 1.0–1.20 / B− FADE_OPPOSITION ×0.50
    C+ DREAM 1.30–1.50 / C− SPURIOUS ×0.00
    """
    skl = signed_kl_value
    if zone == "A":
        return 1.00 if skl >= 0 else 0.00
    if zone == "B":
        if skl >= 0:
            ratio = min(skl / theta_high, 1.0)
            return 1.0 + 0.20 * ratio
        return 0.50
    # zone == "C"
    if skl >= theta_high:
        ratio = min(skl / (theta_high * gamma), 1.0)
        return 1.30 + 0.20 * ratio
    return 0.00
```

`theta_high = 0.10` と `gamma = 2.0` は Vol.II §03 の思想値。合議で動かしうるが Optuna に投げない（§10 合議事項 #2）。

#### 5.3.2 PortfolioParams への接続

```python
# 後方互換フラグ既定 False
kl_filter_enabled: bool = False
kl_theta_high: float = 0.10
kl_gamma: float = 2.0
```

`portfolio_simulator._select_tickets` または `_compute_ev_adj` で、`kl_filter_enabled=True` のとき `ev_adj *= kl_zone_multiplier(zone, signed_kl_value, ...)` を適用する。乗数 0 のマスは自動的に NO_BET に落ちる。

#### 5.3.3 Layer1 純粋契約との関係

signed KL の計算は `implied_prob` を必要とするため、`signed_kl` 自体は市場由来量である。Layer1 学習行列には入れない（Pattern 03 層別配置）。Portfolio 解釈層・Decision 層でのみ参照する。

#### 5.3.4 タスク

| #   | 期間 | 内容                                                                                       |
| --- | ---- | ------------------------------------------------------------------------------------------ |
| 1   | 2 日 | `signed_kl` / `kl_zone_multiplier` + ユニットテスト（6 マス 12 ケース）                    |
| 2   | 3 日 | Portfolio 候補生成段で `signed_kl` 列を付与（market implied は確定オッズから）             |
| 3   | 3 日 | Shadow 評価: `kl_filter_enabled=true` で 4 週評価。ROI / DD / n_bets / Zone 別 Brier の比較レポート |
| 4   | 1 日 | `theta_high`・`gamma` を §5.4 doctrine_penalty 経由で間接探索（直接 Optuna には投げない）   |
| 5   | 2 日 | 採用ゲート PASS → 本番投入（`best_portfolio_config.toml` に書き込み）                       |

### 5.4 P4 — Optuna penalty 注入（doctrine_penalty）

**狙い**: Tenet iv の達成。思想と数値を同じ目的関数で戦わせる（Vol.II §02・Vol.V §03）。

#### 5.4.1 注入する制約一覧

```python
# src/vanguard/analysis/portfolio_optimizer.py
# _objective_value 内に doctrine_penalty を追加

DOCTRINE_BOUNDS = {
    "w_quinella_min": 0.10,       # 中穴党の中心 (Vol.III §01)
    "w_trio_min": 0.10,           # 中穴党のもう一つの中心
    "w_show_min": 0.05,           # 本命党スタンス (Zone A 防御)
    "w_exacta_max": 0.30,         # 過大化禁止 (順序固定は σ が大きい)
    "w_trifecta_max": 0.30,       # 穴党スタンス上限
    "w_frame_quinella_max": 0.20, # 馬連の純度に劣る
}


def _doctrine_penalty(
    params: PortfolioParams,
    *,
    zone_share_actual: dict[str, float] | None = None,
    kl_violation: float = 0.0,
    alpha: float = 0.0,
    beta_zone: float = 1.0,
    beta_kl: float = 1.0,
) -> float:
    """段階的に強める penalty。alpha=0 で現行と同じ挙動（リグレッションなし）."""
    if alpha <= 0.0:
        return 0.0
    p = 0.0
    # 券種配分制約 (Vol.III §01)
    p += beta_zone * max(0.0, DOCTRINE_BOUNDS["w_quinella_min"] - params.w_quinella) ** 2
    p += beta_zone * max(0.0, DOCTRINE_BOUNDS["w_trio_min"] - params.w_trio) ** 2
    p += beta_zone * max(0.0, DOCTRINE_BOUNDS["w_show_min"] - params.w_show) ** 2
    p += beta_zone * max(0.0, params.w_exacta - DOCTRINE_BOUNDS["w_exacta_max"]) ** 2
    p += beta_zone * max(0.0, params.w_trifecta - DOCTRINE_BOUNDS["w_trifecta_max"]) ** 2
    p += beta_zone * max(0.0, params.w_frame_quinella - DOCTRINE_BOUNDS["w_frame_quinella_max"]) ** 2
    # Zone 配分制約 (Vol.II §02)
    if zone_share_actual is not None:
        for z, sh in zone_share_actual.items():
            lo = params.zone_share_min.get(z, 0.0)
            hi = params.zone_share_max.get(z, 1.0)
            p += beta_zone * max(0.0, lo - sh) ** 2
            p += beta_zone * max(0.0, sh - hi) ** 2
    # signed KL Cell 違反 (Vol.II §03)
    p += beta_kl * max(0.0, kl_violation) ** 2
    return alpha * p
```

#### 5.4.2 段階注入

| Phase    | α    | 期待挙動                                                  | Gate 通過判定                                       |
| -------- | ---- | --------------------------------------------------------- | --------------------------------------------------- |
| Baseline | 0.00 | 現行と同じ。最初の trial でリグレッションがないことを確認 | 新 Optuna run が現行 ± 2% 内                        |
| Soft     | 0.05 | 制約違反が最適解とほぼ拮抗する程度                        | Shadow 4 週で採用ゲート PASS                        |
| Firm     | 0.10 | 制約をほぼ強制                                            | Shadow 4 週で採用ゲート PASS、ROI 改善 or DD 改善   |
| Hard     | 0.20 | 制約違反は事実上排除（**上限**。これ以上は思想原理主義に滑る）| 不通過なら Firm に戻し、思想の改訂を合議（§9 ロールバック） |

**重要**: 現行 `best_portfolio_config.toml` の値（`w_quinella=0.130`・`w_trio=0.162`・`w_exacta=0.290`・`w_show=0.155`・`w_frame_quinella=0.038`・`w_trifecta=0.020`）はすべて上記制約を満たすため、**Baseline → Soft への移行は実質ノーリスク**である（既に通っている）。Firm 以降で初めて Optuna 探索が変動する。

#### 5.4.3 留意（v2.1 二層運用との関係）

現行 `best_portfolio_config.toml` は v2.1 二層運用（主軸 4 = exacta / show / trio / wide ：非主軸 4 = win / quinella / frame_quinella / trifecta = 0.7 : 0.3）を `future-work-track.md` §4.4 で確定している。本書の penalty 制約は Soft 段階では v2.1 と矛盾しないが、Firm 以降で v2.1 比率が崩れる可能性があるため、**Firm 以降の昇格時に `future-work-track.md` §4.4 と整合性をチェックする**。

### 5.5 P5 — Decision 層の段階配線

**狙い**: 市場と対峙する処理の正規の置き場を本番化（Vol.V §04）。signed KL（§5.3）・Pre-Off 情報（§5.11）・連敗停止（§5.7）の最終的な居場所。

#### 5.5.1 3 段階配線

| Stage             | 状態                                                                                                                         |
| ----------------- | ---------------------------------------------------------------------------------------------------------------------------- |
| Stage 1（現在）   | 本番 `decision_score_threshold = 0`（実質バイパス）。`decision_scorer` は Shadow で計算のみ・ログ出力。                       |
| Stage 2（Shadow） | `decision_score_threshold = 0.5` を Shadow で 4 週評価。`portfolio_simulator.simulate_windows` に既存 API 経由で渡す。       |
| Stage 3（本番）   | Shadow 通過後、本番 TOML に `decision_score_threshold` を書き込み。false negative rate < 5% を維持できなければ閾値を緩める。 |

#### 5.5.2 v0.2 拡張列

現行 `decision_contract.py` の v0.1 オプション列（`odds_layer1_backtest`・`log_odds_layer1_over_pre_race_db`）に加え、**signed KL と Zone 関連列を v0.2 として追加**する。

```python
# src/vanguard/analysis/decision_contract.py（拡張）
def decision_dataset_v0_2_column_order() -> list[str]:
    base = decision_dataset_v0_1_column_order()
    return [
        *base[:-2],
        # Vol.II §02-§03 の Zone × signed KL 6 マス
        "rank_ratio",
        "zone_label",  # A / B / C
        "implied_prob_normalized",
        "signed_kl",
        "kl_zone_multiplier",
        # Vol.V §05 の Pre-Off チャネル
        "body_weight_today_z",  # 当日馬体重 z-score
        "odds_flow_signed",     # 直前オッズ flow
        *base[-2:],
    ]
```

#### 5.5.3 Decision 学習目的の見直し

現行 `decision_train.py` は `roi > 1` を 2 値分類する LightGBM。**signed KL・rank_ratio・odds_flow を入力に加える**ことで、Decision がレース文脈に応じて自動的に Zone × KL 6 マス・Pre-Off の含意を学習する経路ができる。Doctrine §02 が言う「同じ数値でも Zone A で観測すれば赤信号、Zone B では青信号」を、ルールベースではなく学習で表現する。

#### 5.5.4 起動の合議条件（Vol.IV §03）

本番 `decision_score_threshold = 0 → > 0` への切替は次の 4 条件すべてを満たす場合に合議で行う。

1. Decision スコアラの Shadow 評価が完了し、Brier・ECE の劣化がないこと。
2. Decision スコア閾値を 0.05・0.10・0.20 で walk-forward した結果、ROI / DD / n_bets の三採用ゲートを満たすこと。
3. 「閾値を上げると ROI が上がるが n_bets が減る」のトレードオフが、合議で受容できる範囲であること。
4. Shadow ラン中の不一致レース（Decision の判定と現行 Portfolio の判定が分かれたレース）の事後解析が完了し、Decision 側の判定が思想的に妥当と確認できること。

### 5.6 P6 — race_type 5 分類と三段スコープ構造

**狙い**: Vol.II §04 の race_type 5 分類と Vol.IV §03 の三段トリアージ構造を、Decision 層 hard filter として実装する。「学習は連続体・執行は範囲限定」の二段構え（Tenet ii との整合）。

#### 5.6.1 機械可読な race_type 列

```python
# src/vanguard/analysis/features.py に追加

def classify_race_type(race_meta: dict) -> str:
    """Vol.II §04 の 5 分類."""
    if race_meta.get("track_type") == 2:
        return "SKIP"  # 障害
    if not race_meta.get("jra_track", True):
        return "SKIP"  # 地方所属
    grade = str(race_meta.get("grade", "")).upper()
    n_horses = int(race_meta.get("n_horses", 0))
    if grade == "G1":
        return "G1_small" if n_horses <= 12 else "G1_large"
    if grade in {"G2", "G3", "OP"}:
        return "OP_G2_G3"
    return "CONDITIONAL"  # 平地・中央・1 勝〜新馬
```

#### 5.6.2 三段スコープ構造の装置化（Vol.II §04 / Vol.IV §03）

| スコープ          | 対応 race_type                                                  | Layer1 / Decision 責務                                                                                                         |
| ----------------- | --------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------ |
| 参戦圏 Engagement | `G1_small` / `G1_large` / `OP_G2_G3` / `CONDITIONAL`            | Layer1 が予測、Decision 層が思想下限・`decision_score_threshold` を適用して最終 ticket を出力。本格分析対象。                  |
| 監視圏 Monitoring | `CONDITIONAL`（min_ev_override 緩和外レース）                   | Layer1 は予測する（連続性原理）。Decision 層は `min_ev_override` で ticket 出力を抑制。Shadow ラン上で追跡。                   |
| 除外圏 Exclusion  | `SKIP`                                                          | Layer1 学習データに含める（Tenet ii）が、Decision 層が hard filter で必ず NO_BET。                                              |

#### 5.6.3 PortfolioParams 拡張案

```python
race_type_filter_enabled: bool = False
race_type_skip_set: set[str] = Field(default_factory=lambda: {"SKIP"})
race_type_min_ev_override: dict[str, float] = Field(
    default_factory=lambda: {
        "G1_small": 1.05,
        "G1_large": 1.10,
        "OP_G2_G3": 1.10,
        "CONDITIONAL": 1.15,
    }
)
```

#### 5.6.4 段階導入

Phase 1 は `race_type_filter_enabled=False`（既定）で `race_type` 列の付与のみ。Phase 2 で SKIP の hard filter を Shadow で確認 → 本番。Phase 3 で `min_ev_override` を有効化（per-type EV ハードル分離）。**早すぎる per-type 化は過学習を招く**ため、Phase 3 は §5.4 doctrine_penalty の Firm 通過後とする。

### 5.7 P7 — 連敗停止の自動化（auto-halt triggers）

**狙い**: Vol.IV §01 の σ 管理「層 2 連敗停止」の自動化。**§5.1 P1 ¼ Kelly 本番起動と同一 PR セット**で導入する。

#### 5.7.1 トリガ定義

```python
# src/vanguard/analysis/auto_halt.py（新規）

AUTO_HALT_TRIGGERS = [
    {
        "name": "consecutive_losses_20",
        "condition": "consecutive_losses >= 20",
        "action": "halt_until_manual_review",
    },
    {
        "name": "rolling_50_roi_below_0_85",
        "condition": "rolling_roi(window=50) < 0.85",
        "action": "halt_until_manual_review",
    },
    {
        "name": "rolling_100_drawdown_25pct",
        "condition": "rolling_drawdown(window=100) < -0.25",
        "action": "halt_until_manual_review",
    },
    {
        "name": "weekly_roi_below_0_7",
        "condition": "weekly_roi < 0.7",
        "action": "warn",
    },
]
```

#### 5.7.2 装置化

- `staking_mode` に新値 `"halt"` を追加。`PortfolioParams.staking_mode: Literal["fixed", "fractional_kelly", "halt"]`。
- `auto_halt_check(history)` を Decision 層に組み込み、トリガ発火時に `staking_mode = "halt"` へ自動切替＋通知。
- **復帰は合議のみ**（個人の判断で復帰させない）。`docs/guide/operations-guide.md` §X に正本化（§11.1 同期）。

#### 5.7.3 Vol.III §04・Vol.IV 付録 IV-B の 15 状況のうち装置化可能項目

15 状況のうち項目 1–8 は心理規律（コードで強制できない）、項目 9–15 は装置化可能（§5.6 race_type filter・§5.8 暗黙知特徴量・§5.10 敗因タクソノミーで装置化）。本書は項目 9–15 を §5.6・§5.8・§5.10 に分散させ、項目 1–8 は §5.13 週次レポート＋四半期合議の文化的規律として扱う。

### 5.8 P8 — 暗黙知 10 特徴量（Layer1 学習可 9 + Decision のみ 1）

**狙い**: Vol.II §07 の 10 暗黙知特徴量を段階導入する。観察境界 L2（間接代理）を Vanguard の語彙に翻訳する。

#### 5.8.1 10 特徴量の Layer1 純粋契約整合性

| #   | 特徴量                       | Layer1 純粋契約 | 既存実装の有無                                                  |
| --- | ---------------------------- | --------------- | --------------------------------------------------------------- |
| i   | `body_weight_z_3runs`        | 学習可          | `weight_change_rate` あり。**直近 3 走平均からの z-score が未** |
| ii  | `jockey_change_direction`    | 学習可          | `prev_jockey_cd` は loader まで来ているが特徴量化されていない   |
| iii | `workout_time_z`             | 学習可          | 凍結項目（調教タイム系特徴量）。**凍結解除されるまで導入不可**   |
| iv  | `workout_consistency_score`  | 学習可          | 同上                                                            |
| v   | `distance_change_signed`     | 学習可          | `class_change` あり、距離差は未                                 |
| vi  | `style_consistency`          | 学習可          | `horse_stalker_prob`・`horse_closer_prob` あり、3 走一貫性は未  |
| vii | `rest_pattern`               | 学習可          | `interval_days` あり、カテゴリ化は未                            |
| viii| `prev_time_delta`            | 学習可          | `prev_last_3f` あり、勝ち馬時計差は未                           |
| ix  | `odds_flow_signed`           | **禁止列**      | 完全に未。Decision 層のみ（§5.11）                              |
| x   | `form_peak_index`            | 学習可          | 完全に未                                                        |

**注意**: iii・iv（調教時計系）は `docs/guide/strategy-and-roadmap.md` の凍結項目である。本書は凍結方針を尊重し、**凍結解除の合議が確定するまで導入しない**（§10 合議事項 #6）。

#### 5.8.2 段階導入

| 段階  | 対象                                                            | 規律                                                                                               |
| ----- | --------------------------------------------------------------- | -------------------------------------------------------------------------------------------------- |
| W10A  | i `body_weight_z_3runs` / ii `jockey_change_direction`          | 1 つずつ Layer1 に追加 → WFwd → SHAP 確認 → Brier 比較。一度に複数追加しない。                     |
| W10B  | v `distance_change_signed` / vi `style_consistency` / vii `rest_pattern` | 同上。`feature-selection-protocol.md` §6 の ablation 証跡を満たす。                            |
| W10C  | viii `prev_time_delta` / x `form_peak_index`                    | 同上。                                                                                             |
| W11   | ix `odds_flow_signed`                                           | Decision 層のみ。`decision_contract.py` v0.2 列に追加（§5.5.2）。本番起動は §5.5 Stage 3 とセット。 |
| 凍結  | iii `workout_time_z` / iv `workout_consistency_score`           | 調教タイム系凍結が解除されるまで導入しない（§10 合議事項 #6）。                                    |

#### 5.8.3 SHAP 方向監視

各特徴量について四半期ごとに SHAP の方向が意図と整合しているかを確認する（Vol.II §07 末尾）。意図と逆方向の SHAP は「データ汚染」または「思想の誤り」のサインである。検出時は §9 思想ロールバック手順を起動する。

### 5.9 P9 — race-meta 層（pace_scenario_prob）

**狙い**: Vol.II §06 の race-meta 層を新設する。per-horse Layer1 とは別に、レース単位の予測（pace_scenario_prob・track_bias）を独立に算出する。

#### 5.9.1 race-meta 層の責務

```python
# src/vanguard/analysis/race_meta.py（新規）

def predict_race_meta(race_features: dict) -> dict:
    """Vol.II §06 の race-meta 出力."""
    return {
        "pace_scenario_prob": {
            "SUPER_HIGH": ...,
            "HIGH": ...,
            "MIDDLE": ...,
            "SLOW": ...,
            "SUPER_SLOW": ...,
        },
        "pace_controller_horse_idx": int,
        "pace_controller_strength": float,
        "track_bias_pred": {
            "inner_outer": float,
            "front_back": float,
        },
    }
```

#### 5.9.2 per-horse Layer1 との関係

race-meta 層は **per-horse Layer1 の入力ではない**（Vol.II §06）。Decision 層が per-horse の `calibrated_p` と race-meta の `pace_scenario_prob` を独立に読み、整合性を判定する。これは因果の方向を保つ設計選択である。

例外: `own_pace_consistency`（自身の脚質一貫性 = §5.8.vi `style_consistency`）のような per-horse 量は Layer1 に含めてよい。「per-horse か race-meta か」は因果の方向で判断する。

#### 5.9.3 Decision 層での読み

```
DECISION READ 01: 馬の style_pred = "差し" かつ pace_scenario_prob[HIGH] > 0.50
    → Decision スコア +0.04（差し馬がハイペース展開で恵まれる）

DECISION READ 02: pace_controller_strength > 0.80 かつ pace_scenario_prob[SUPER_SLOW] > 0.30
    → 後方差し馬の Decision スコアを -0.05（逃げ独走パターンで後方が届かないリスク）
```

#### 5.9.4 段階導入

Phase 1（W14）は race-meta 層の予測モデル学習のみ。Phase 2 で Decision 層から読む（§5.5 Stage 2 連動）。Phase 3 で本番起動。**早期に Layer1 入力に混ぜることを禁ずる**（因果の方向の混乱を避ける）。

### 5.10 P10 — 敗因タクソノミー 6 値

**狙い**: Vol.II §05 の敗因 6 値分類を per-horse 特徴量として導入する。Layer1 学習可。

#### 5.10.1 6 つの敗因コード

```python
# src/vanguard/analysis/features.py に追加

LOSS_REASON_CODES = ("NORMAL", "PACE_UNFAVOR", "POSITION_LOSS", "TROUBLE", "TRACK_BIAS", "CONDITION_OFF")


def loss_reason_taxonomy(prev_race: dict) -> str:
    """Vol.II §05 の 6 値分類."""
    # 判定基準は Vol.II §05 表参照
    ...
```

#### 5.10.2 特徴量化

```python
# per-horse one-hot encoding
prev_loss_normal: bool
prev_loss_pace: bool
prev_loss_position: bool
prev_loss_trouble: bool
prev_loss_track_bias: bool
prev_loss_condition: bool

# 直近 3 走集計
loss_pace_count_3runs: int
loss_position_count_3runs: int
loss_trouble_count_3runs: int
```

#### 5.10.3 Layer1 純粋契約との整合

すべての敗因コードは市場由来量を含まない（オッズ・人気を参照しない）。Layer1 純粋契約の禁止列には追加しない。Layer1 学習可・Decision 層の解釈にも有効。

#### 5.10.4 Decision 層での読み

Vol.II §05 が示す 4 つの DECISION READ（展開負けの巻き返し・不利明けの信頼・気配負けの警戒・馬場負けの巻き返し）を Decision 層の boost / penalty として実装する。

### 5.11 P11 — Pre-Off 情報チャネル（Decision 専用）

**狙い**: Vol.V §05 の Pre-Off チャネル設計。締切後〜発走前の情報を Decision 層が唯一の窓口として読む。Layer1 純粋契約は守る。

#### 5.11.1 3 つのチャネル

| チャネル        | 入手時期       | Vanguard の活用                                                                  |
| --------------- | -------------- | -------------------------------------------------------------------------------- |
| 直前馬体重      | 発走 30 分前   | Decision 層で `body_weight_today_z` として読む。±10kg 急変は警戒。               |
| 最終オッズ flow | 締切〜発走     | Decision 層で `odds_flow_signed` として読む（§5.8 #ix）。Layer1 純粋契約の禁止列。 |
| パドック報告    | 発走 15 分前   | テキスト埋め込みベクトルで Decision 層へ。低優先機能（実装は将来）。              |

#### 5.11.2 Decision 層の入力契約クラス（Vol.IV §06）

```python
# src/vanguard/analysis/decision_contract.py に追加

class DecisionInputContract:
    """時間軸別入力の契約 (Vol.IV §06)."""

    PRE_RACE_FEATURES: set[str] = {
        "calibrated_p", "p_pred", "shap_top_features",
        "body_weight_z_3runs", "jockey_change_direction",
        # 暗黙知 Layer1 学習可 9 種
        ...
    }
    PRE_OFF_FEATURES: set[str] = {
        "body_weight_today_z", "odds_flow_signed", "paddock_note",
    }
    POST_RACE_FEATURES: set[str] = {
        "result_position", "running_time", "passing_orders",
        "loss_reason_code",  # 敗因タクソノミー
    }

    @classmethod
    def assert_legal_input(cls, decision_time: datetime, features: set[str]) -> None:
        """締切前の Decision 計算に post-race 特徴量を渡したら例外."""
        ...
```

#### 5.11.3 直前情報の重みづけ規律（Vol.V §05）

- Decision スコアへの寄与上限: 直前情報全体の寄与は Decision スコアの **0.20** を超えない。
- 方向の整合性: 直前情報が Layer1 と逆方向に動く場合、「警戒」として読むが Decision スコアを直接 boost / penalty しない。
- サンプル安定性: `odds_flow_signed` は単一ソースなので過大評価しない。複数ソースの直前情報が一致したときのみ強い boost / penalty を許す。

### 5.12 P12 — 三段トリアージと NO_BET 透明化

**狙い**: Vol.IV §03 の「機会損失の意図的受容」と三段トリアージ構造を装置化する。「待ち」を制度として運用する。

#### 5.12.1 NO_BET の三発火源を週次レポートで分離（Vol.IV §03）

```json
// artifacts/monitoring/mvp_weekly/<week>.json
"no_bet_breakdown": {
    "ev_insufficient_count": 38,
    "milp_infeasible_count": 6,
    "decision_score_below_count": 12,
    "race_type_skip_count": 4,
    "total_no_bet": 60,
    "total_races": 84,
    "no_bet_rate": 0.71
}
```

#### 5.12.2 三段スコープのモニタリング（Vol.II §04 / Vol.IV §03）

```json
"triage_breakdown": {
    "engagement_zone_races": 18,  // 参戦圏
    "monitoring_zone_races": 24,  // 監視圏
    "exclusion_zone_races": 42    // 除外圏 (SKIP)
}
```

#### 5.12.3 「待ち」のメンタル維持装置（Vol.IV §03）

| 装置                  | 内容                                                                                       |
| --------------------- | ------------------------------------------------------------------------------------------ |
| NO_BET の透明化       | 週次レポートに発火源内訳を必ず含める。理由が見える「待ち」は耐えられる。                   |
| Shadow ラン併走       | 「もし NO_BET をしなかったらどうなったか」を Shadow で追跡。事後的に「待ってよかった」を確認。 |
| 四半期合議            | NO_BET 比率が想定より高い場合、Optuna penalty の見直し・採用ゲートの確認を合議。個人で判断しない。 |

### 5.13 P13 — doctrine_alignment 週次レポート

**狙い**: Vol.V §04 の責務分離と Vol.IV §07 の心理規律を運用監視に持ち込む。「自分が今どこにいるか」を週次で可視化する。

#### 5.13.1 週次レポートに追加する集計

```json
// artifacts/monitoring/mvp_weekly/<week>.json
"doctrine_alignment": {
    "zone_share": {"A": 0.32, "B": 0.51, "C": 0.17},
    "zone_share_within_anchor": true,
    "signed_kl_distribution": {
        "cell_a_plus_count": 4,
        "cell_a_minus_skip_count": 2,
        "cell_b_plus_buy_count": 8,
        "cell_b_minus_fade_count": 5,
        "cell_c_plus_dream_count": 1,
        "cell_c_minus_spurious_count": 12
    },
    "school_classification": "mid-tier hunter",
    "hit_rate": 0.27,
    "avg_payout_multiplier": 5.4,
    "auto_halt_status": "active",  // active / warn / halt
    "doctrine_penalty_alpha": 0.05  // 現在の α 段階
}
```

#### 5.13.2 school_classification の判定（Vol.II §01 / 監視のみ）

| 派閥   | hit_rate  | avg_payout | 含意                                       |
| ------ | --------- | ---------- | ------------------------------------------ |
| 本命党 | ≥ 0.40    | < 3.0×     | 控除率に負けやすい領域。`zone_a` 比率に注意 |
| 中穴党 | 0.20–0.35 | 4–25×      | Vanguard が陣取るべき戦場（Cell B+ 中心）   |
| 穴党   | < 0.10    | > 20×      | 分散管理破綻の警告                          |

**重要**: 本ダッシュボードは可視化と監視のみが目的であり、出力に応じて自動で配分を変えるものではない。配分変更は §5.4 Optuna penalty の合議で行う（§6.3 比喩定数化禁止と整合）。

#### 5.13.3 SYSTEM_LOSS / OVERRIDE_LOSS / DISCIPLINE_LOSS / EXTERNAL_LOSS の記録（Vol.IV §07）

負けた週の理由を 4 区分で分けて記録する。

| ラベル              | 責任      | 内容                                                                  |
| ------------------- | --------- | --------------------------------------------------------------------- |
| SYSTEM_LOSS         | 数値の責任| Vanguard 出力どおりに賭けて負けた。運用者は責任を負わない。            |
| OVERRIDE_LOSS       | 運用者    | Vanguard 出力を override した結果負けた。心理規律改善に使う。         |
| DISCIPLINE_LOSS     | 合議      | 連敗停止トリガ発火中に復帰させて負けた。復帰判定の規律を改善する。   |
| EXTERNAL_LOSS       | —         | 馬場急変・降板・競走中止等。頻発するなら race_type の見直しを合議。   |

### 5.14 P14 — PL 同時着順分布の Portfolio simulator 移植

**狙い**: Vol.I §07 四段論法「相手段」での同時分布整合性。API 側に既にある PL を simulator に展開する。

#### 5.14.1 設計

- `src/vanguard/analysis/plackett_luce.py`（新規）に純粋関数版を抽出。`prediction_service._sample_plackett_luce_ranking` と共有。
- `portfolio_simulator` の `trio` / `trifecta` / `quinella` / `exacta` EV 計算で PL 同時分布を選択肢として導入（既存独立近似はフォールバック）。
- `PortfolioParams` に `joint_distribution_mode: Literal["independent", "plackett_luce"]` を追加。

#### 5.14.2 計算コスト管理

- MC サンプル数 N = 1000〜5000 を `plackett_luce_mc_samples` として可変。
- 計算時間 ≤ 現行 × 1.3 を遵守（Vol.04 旧 §06 Gate 2 相当）。
- 不可なら API 専用に戻し、Portfolio は独立近似を維持する。

### 5.15 P15 — PAT 5 方式翻訳（将来・実発注 API 解凍時）

**狙い**: Vol.III §02 の 5 方式（通常・ながし・ボックス・フォーメーション・応援馬券）への翻訳出力スキーマ。

#### 5.15.1 現状と方針

- 実発注 API は `docs/guide/strategy-and-roadmap.md` 凍結項目。
- 本書は **凍結方針を尊重**し、PAT 5 方式の本格導入は実発注解凍まで保留する（§6.2 棄却項目と整合）。
- ただし、MILP 点買いと PAT 方式の **数値的等価性を保証する Pure Function** の準備は将来のために進めうる（合議事項 §10 #5）。

### 5.16 P16 — Operator UX Doctrine の段階導入

**狙い**: Vol.V §06-a の翻訳採用。「単体レース最適化の見た目で操作させ、バックグラウンドでは全体最適化の制約を適用する」という UX 原則を、`docs/spec/webui-guide.md` と `frontend/` に段階的に実装する。これは §3.0.1 階層構造の運用面具現であり、§5.5 Decision 層段階配線（P5）と並走させる（同源の理由ラベルを UI に流すため）。

#### 5.16.1 現状

- バックエンド: Decision 層から `decision_score`・`guardrail_reasons`・`rollback_reason` が出力されている（§5.5 / §5.7）。
- フロントエンド: `frontend/` 配下の Next.js + shadcn/ui に各レースの推奨表示はあるが、「なぜ買わないか」のラベル開示は未整備。
- 仕様正本: `docs/spec/webui-guide.md` に Operator UX の節は未設置。
- 結論: バックエンドが出すべきもの（理由種別）は揃いつつあるが、**フロントエンドと正本仕様が未追随**である。

#### 5.16.2 設計原則（Vol.V §06-a の転写）

| 原則                                  | UX 上の具体                                                                                                                            |
| ------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------- |
| 数式は隠してよい、理由は隠してはならない | EV 値・Kelly 比率・MILP 制約値などの内部数値は UI に出さない。ただし「EV ゲート未達」「予算上限到達」「ガードレール発火中」などの**種別ラベル**は必ず出す。     |
| 戦術の見た目・戦略の中身              | UI 上は単体レース最適化モードの見た目を保ち、全体最適制約はバックグラウンドで適用する。`single_race_opt` と `long_horizon` の 2 経路が同じ制約フレームを参照する（§3.0.1）。 |
| 上書き機能の誘惑への封じ込め          | 「制約を回避して買う」機能は本書では実装しない（§10 合議事項 #14）。仮に将来実装する場合も理由の記録（`override_reason` カラム）を必須化する。                |

#### 5.16.3 3 層 UX 構造（Vol.V §06-a 図）

| Layer  | 役割                | UI 上の表現                                                                                          |
| ------ | ------------------- | --------------------------------------------------------------------------------------------------- |
| LAYER 01 | ユーザーが見る世界 | 「このレース、買うか見送るか」— 単体レースの予測・推奨・理由のみ表示。ポートフォリオ残予算・週次見送り率は非表示。 |
| LAYER 02 | システムが処理する世界 | EV ゲート・資金上限・MILP 制約・ガードレールが自動適用される。ユーザーは結果（BET / NO_BET）だけ受け取る。  |
| LAYER 03 | ユーザーへの返却     | 「EV ゲート未達」「今週の予算上限に達した」「ガードレール発火中」— 理由の種別ラベルだけ開示する。           |

#### 5.16.4 段階移行（Vol.V §06-a 論点との対応）

| Phase                  | 内容                                                                                                                              | 判定基準                                                                            |
| ---------------------- | --------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------- |
| **Stage 0 仕様策定** (W5)| `docs/spec/webui-guide.md` に「Operator UX Doctrine」節を新設。理由ラベル文言体系を §10 合議事項 #14 で確定。                       | 仕様 PR レビュー通過。理由ラベル文言が `guardrail_reasons` キーと 1:1 対応していること。 |
| **Stage 1 バックエンド配線** (W6–W7) | API 側で `no_bet_label: Literal[...]` を出力するエンドポイントを追加。`docs/spec/api-spec.md` 同期。                                  | OpenAPI スキーマと frontend 型生成が一致（`uv run task api:export-openapi`）。      |
| **Stage 2 フロントエンド v0.1** (W8–W9)| 各レースの BET/NO_BET 表示に理由ラベルを表示（数値は出さない）。shrink フェーズインジケータを出す。                                  | ESLint / Prettier / TypeScript 通過。ユーザー受け入れ（運用責任者 1 名以上のレビュー）。 |
| **Stage 3 採用判定** (W10) | 運用者試用 2 週で「理由ラベルだけで意思決定できるか」を評価。`docs/analysis/evidence/W10_ux_review.md` に証跡。                       | 「単体レース判断を理由ラベルだけで完結できる」のレビュー合意。                       |
| **Stage 4 本番固定** (W11) | shrink インジケータ・理由ラベルを本番 UI に固定。`webui-guide.md` を Draft → Stable に格上げ。                                          | 採用ゲート相当の UI 採用判定 PASS。Rollback 条件: UI 起因で誤発注または誤見送りが発生したら即時 v0.1 へ巻き戻す。 |

#### 5.16.5 タスク

| #   | 期間 | 内容                                                                                          |
| --- | ---- | --------------------------------------------------------------------------------------------- |
| 1   | 1 日 | `docs/spec/webui-guide.md` に「Operator UX Doctrine」節を新設（仕様 PR）                       |
| 2   | 2 日 | `guardrail_reasons` キー一覧と UI ラベル文言の対応表を §10 合議事項 #14 で確定                   |
| 3   | 3 日 | バックエンドに `no_bet_label` 出力（`src/vanguard/services/prediction_service.py` 拡張）       |
| 4   | 1 日 | OpenAPI エクスポート＋ frontend 型生成（`uv run task api:export-openapi`）                    |
| 5   | 5 日 | `frontend/` で理由ラベル表示コンポーネントを実装（shadcn/ui のバッジ＋ Tooltip）              |
| 6   | 2 日 | shrink フェーズインジケータ（dashboard ヘッダ）                                                |
| 7   | 2 日 | 運用責任者試用 2 週分の証跡（`docs/analysis/evidence/W10_ux_review.md`）                       |
| 8   | 1 日 | 採用判定通過後の本番 UI 固定＋ `webui-guide.md` 格上げ                                         |

#### 5.16.6 Vol.V §06-a 論点との対応表

| Vol.V §06-a の論点              | 本書の対応                                                                                                      |
| ------------------------------- | --------------------------------------------------------------------------------------------------------------- |
| 透明性: ブラックボックス化      | Stage 2 で理由ラベルを最低限開示（数値詳細は出さない）。                                                        |
| 設計: 上書き機能の誘惑          | 本書では実装しない。§10 合議事項 #14。仮に実装する場合も `override_reason` 記録を必須化する。                    |
| 実装: 2 経路の制約統合          | §3.0.1 階層構造・§8.1 不変条件で `single_race_opt` / `long_horizon` の同一制約フレーム参照を要件化。           |
| 信頼: shrink フェーズ中の体験    | Stage 2 で shrink インジケータを dashboard ヘッダに出す（数値は出さず、「縮退中」「通常運用」等のフェーズ名のみ）。 |

## 6. 採用しない（または慎重に扱う）思想

本節は Doctrine が提示しても**採用すべきでない**主張を明示する。資料を読むときに鵜呑みにすべきでない箇所である。

### 6.1 Doctrine 側が自己撤回している主張

| 主張                                                                | 撤回の根拠                                                                                                    |
| ------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------- |
| Track D（新馬・未勝利の独立モジュール）                              | Vol.V §02 で「Tenet ii 連続性原理に反する」「観測量の不足が真の問題」として不採用と再確認。現行 Vanguard は最初からこの方向。 |
| Track A / B / C 命名                                                | Vol.V §02 で「Vanguard 側の Stage1 / Meta / Portfolio 命名を採用、命名のみ拒否」。§11.4 翻訳辞書を維持。      |
| Vol.III 初版「Zone B が主戦場」                                     | Vol.I §03 で「レンズと戦場の混同」として明確に否定済み。Cell B+（BUY マス）と表現を改める。                   |
| Vol.III 初版 絶対人気順位による Zone 定義（1-3 / 4-8 / 9+）         | Vol.II §02 で `rank_ratio = popularity / n_horses` に改訂済み。少頭数戦・多頭数戦で意味が壊れる。            |

### 6.2 現行エンジニアリング証跡により棄却すべき項目

#### 6.2.1 P(ruin) 比喩の定数化（Vol.IV §02 が明示的に禁止）

```python
# ❌ 禁止
five_year_survival_rate_honmei = 0.78
five_year_survival_rate_naka = 0.55
five_year_survival_rate_ana = 0.18
```

- **棄却理由**: Vol.IV §02 で「比喩を定数化すると思想の劣化」として明示的に禁止。
- **代替**: 実証的定数（`roi_proxy_corrected ≥ 1.00`・`max_drawdown ≥ -0.20`・`n_bets ≥ 150`）で運用。
- **本書の判断**: §5.13 school_classification は可視化のみ（自動配分変更しない）。比喩は本書（思想素材集）と Doctrine にのみ残す。

#### 6.2.2 Optuna に思想を直接埋め込む（Vol.V §02 が拒否）

- **棄却理由**: Vol.V §02 で「思想原理主義に滑る」「思想を Optuna が反証できなくなる」「α=0 段階の後方互換が確保されない」と明示。
- **代替**: §5.4 doctrine_penalty の段階注入。
- **本書の判断**: 探索空間禁止ではなく目的関数 penalty。

#### 6.2.3 人気帯 weighted loss / `roi_proxy_weight=linear|sqrt` の Layer1 再導入

- **棄却理由**: A2 棄却歴あり。`execution-backlog.md` の H27（`roi_proxy_weight_mode=linear`）・H28（`sqrt`）スモークでいずれも H20 より悪化。H1〜H72 の研究レーンは 2026-04-29 に打ち切り済み。
- **本書の判断**: P5-1 異種モデル ensemble の研究完了まで凍結する。

#### 6.2.4 「中穴党向け＝馬連／三連複中心」を Vanguard に直接コピー

- **棄却理由**: 現行 `best_portfolio_config.toml` は `w_exacta ≈ 0.290`（馬単首位）で、Optuna が ROI / DD を最大化した結果である。
- **本書の判断**: Doctrine Vol.V §03 が言うように「思想と数値を penalty で戦わせる」。`w_exacta_max = 0.30` の上限を §5.4 で penalty 注入し、現行値（0.290）は範囲内なので影響なし。**「現行を否定せず、暴走を防ぐ」が正しい姿勢**。

#### 6.2.5 実発注 API 統合を急ぐ主張

- **棄却理由**: `docs/guide/strategy-and-roadmap.md`「凍結項目」に明示。
- **本書の判断**: Vol.III §02 が言外に促す「PAT 出力スキーマの早期完成」も、実発注を前提とする限り凍結方針を尊重する。§5.15 で保留。

#### 6.2.6 調教タイム系特徴量（Vol.II §07 暗黙知 iii・iv）

- **棄却理由**: `docs/guide/strategy-and-roadmap.md`「凍結項目」に明示。
- **本書の判断**: §5.8 P8 暗黙知 10 のうち iii・iv のみ、凍結解除合議が確定するまで導入しない（§10 合議事項 #6）。

### 6.3 そのまま読むとリスクのある言い回し

| 言い回し                                   | 注意点                                                                                                                                                                                                   |
| ------------------------------------------ | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 「全 Zone の馬を予測する」（Vol.I §03）    | これは Layer1 の話で、Portfolio は Zone 別 EV 閾値で結果として Zone A の多くを skip しうる。「全 Zone で買う」と誤読しないこと。                                                                         |
| 「破産確率 P(ruin) ∝ exp(-2μB/σ²)」        | 一様 Wiener 過程近似であって、実際の競馬ベットの相関構造は反映しない。**式の値が下がる方向は目安として使い、絶対値を信用しない**。本書は P(ruin) の絶対値を運用ゲートに使わない。                        |
| 「5 年生存率 78 / 55 / 18%」               | 思想を伝える比喩であって、コードの定数として使うべきものではない。§5.13 school_classification は可視化のみ。                                                                                            |
| 「ensemble は異種モデルを混ぜれば効く」    | 現行は P5-1 で「GBDT 族の logloss 不変」を実証済み。Transformer / MLP / Ridge のような帰納バイアスの異なるモデルが必要、というのは正しいが、効くか否かは個別検証（OOF stacking + Brier / ECE 改善）が必須。 |

### 6.4 命名のためだけの上書きを避ける

| 上書きを避ける用語        | Vanguard で採用する名前                  | 翻訳辞書（§11.4）の参照              |
| ------------------------- | ---------------------------------------- | ------------------------------------ |
| Track A / B / C           | Stage1 / Meta / Portfolio                | Vol.V §02・本書 §11.4                |
| Defense / Core / Satellite | v2.1 二層運用（主軸 4 : 非主軸 4 = 7:3） | `future-work-track.md` §4.4・§10 #4  |
| 「主戦場」（Zone B）      | Cell B+（BUY マス）                      | Vol.V §02                            |

## 7. 16 週ロードマップ

§5 の採用 14 項目を 16 週で消化する案を示す。Doctrine Vol.IV §05 の検証鎖と Vol.IV 付録 IV-A の採用ゲートを 3 段階のゲートで運用する。**P16 Operator UX Doctrine** は P5 Decision 層配線と理由ラベルを同源とするため、W5–W11 で並走させる（同一 PR セットではないが、Decision 出力と UI ラベルの整合性を保つために合議で同期させる）。

### 7.1 優先度（上位 5 つだけ動かせばよい）

| 優先度 | 取り組み                                                                 | 影響レイヤ              | 難度 | 期待効果                                                           |
| ------ | ------------------------------------------------------------------------ | ----------------------- | ---- | ------------------------------------------------------------------ |
| P1     | ¼ Kelly 本番活性化 + 連敗停止自動化 (§5.1 + §5.7)                        | Portfolio + Decision    | 低   | σ 管理の本丸。Tenet iii の本番達成                                 |
| P2     | Zone Doctrine 薄い導入 (§5.2)                                            | features + Portfolio    | 中   | Tenet i の基盤。Layer1 不変                                        |
| P3     | signed KL × Zone 6 マス (§5.3)                                           | Portfolio + Decision    | 中   | Vol.II §03 の中心装置。Cell A− 自動 skip / Cell B+ 主戦場          |
| P4     | Optuna penalty 注入 (§5.4)                                               | portfolio_optimizer     | 低   | Tenet iv の本丸。思想と数値の決闘場                                |
| P5     | Decision 層段階配線 (§5.5)                                               | Decision (Shadow→本番)  | 高   | 市場と対峙する処理の正規の置き場。検証鎖は最重                     |
| P16 ⓘ  | Operator UX Doctrine（§5.16・P5 並走）                                   | Spec + Frontend         | 中   | Vol.V §06-a の運用面具現。理由ラベルが見えると規律が守りやすい     |

### 7.2 ロードマップ（16 週）

| 週        | タスク                                              | レイヤ              | 対応 §    | 判定 / ゲート                                                          |
| --------- | --------------------------------------------------- | ------------------- | --------- | ---------------------------------------------------------------------- |
| W1        | ¼ Kelly Shadow 評価開始 + 連敗停止トリガ実装         | Portfolio + Decision| §5.1 §5.7 | Shadow ROI が本番 ROI ± 5% 内                                          |
| W1–W2     | Zone Doctrine 薄い導入（観測専用）                  | Portfolio           | §5.2      | `zone_share.json` 週次出力、リグレッション 0                           |
| W2        | Optuna penalty Baseline（α=0）                      | portfolio_optimizer | §5.4      | 新 Optuna run が現行 ± 2% 内                                           |
| W3        | ¼ Kelly 本番半移行（⅛ Kelly）                       | Portfolio           | §5.1      | 採用ゲート PASS                                                        |
| W3–W4     | Optuna penalty Soft（α=0.05）                       | portfolio_optimizer | §5.4      | Shadow 4 週 PASS                                                       |
| W4        | doctrine_alignment 週次レポート本番化               | Monitoring          | §5.13     | 週次 JSON に `doctrine_alignment` ブロック出力                         |
| **▸ W4**  | **Gate 1: σ 管理通過判定**                          | —                   | —         | 採用ゲート PASS、¼ Kelly Shadow 維持、auto-halt 装置稼働確認            |
| W5        | ¼ Kelly 本番フル（¼ Kelly）                         | Portfolio           | §5.1      | 採用ゲート PASS 継続                                                    |
| W5–W6     | signed KL × Zone 6 マスの Portfolio 注入            | Portfolio           | §5.3      | Shadow で Cell A− / Cell C− の skip 件数記録                          |
| W6–W7     | race_type 5 分類 + 三段スコープ + 障害 SKIP         | features + Portfolio| §5.6      | 過去 WFwd で ROI 改善幅測定                                            |
| W7–W8     | 敗因タクソノミー 6 値の Layer1 学習列追加           | features            | §5.10     | SHAP 確認、Brier 改善                                                  |
| W8        | 三段トリアージ・NO_BET 透明化の週次レポート         | Monitoring          | §5.12     | `no_bet_breakdown` ・ `triage_breakdown` 出力                          |
| **▸ W8**  | **Gate 2: Zone × KL 通過判定**                      | —                   | —         | Brier / ECE 維持、Zone 別ゲート PASS、計算時間制約遵守                |
| W9        | Optuna penalty Firm（α=0.10）                       | portfolio_optimizer | §5.4      | Shadow で制約違反解消、ROI 改善 or DD 改善                              |
| W9–W10    | 暗黙知 10 特徴量 Phase A（i・ii・v・vi・vii）       | features            | §5.8      | 1 つずつ Layer1 追加、SHAP 確認                                        |
| W10–W11   | race-meta 層（pace_scenario_prob）学習             | features (race-meta)| §5.9      | per-race 予測モデル完走、Brier 確認                                    |
| W11       | Decision v0.2 列追加（signed KL・Pre-Off）          | Decision            | §5.5 §5.11| `decision_dataset_v0_2_column_order()` 完了                            |
| W11–W12   | 暗黙知 Phase B（viii・x）+ `odds_flow_signed`       | features + Decision | §5.8      | Layer1 学習可 9 完了、Decision 専用 1 完了                             |
| W12       | Decision 学習 v0.2（signed KL・Pre-Off 列込み）      | Decision            | §5.5      | Shadow false negative < 5%                                             |
| **▸ W12** | **Gate 3: 暗黙知 + Decision v0.2 通過判定**         | —                   | —         | SHAP 寄与 ≥ 既存 top-5、Decision Shadow PASS、ablation 証跡完了      |
| W5        | **P16 Stage 0**: `webui-guide.md` Operator UX 節新設・理由ラベル文言確定 | Spec / Frontend     | §5.16     | 仕様 PR レビュー通過、ラベル ↔ `guardrail_reasons` 1:1 対応            |
| W6–W7     | **P16 Stage 1**: API `no_bet_label` 出力・OpenAPI 同期       | API / Frontend      | §5.16     | `uv run task api:export-openapi` の差分ゼロ                            |
| W8–W9     | **P16 Stage 2**: Frontend v0.1（理由ラベル＋ shrink インジ） | Frontend            | §5.16     | ESLint / Prettier / TypeScript PASS、運用責任者レビュー PASS           |
| W10       | **P16 Stage 3**: UX 採用判定（運用者試用 2 週レビュー）       | 合議 / Frontend     | §5.16     | `docs/analysis/evidence/W10_ux_review.md` に証跡                       |
| W11       | **P16 Stage 4**: 本番 UI 固定・`webui-guide.md` を Stable 格上げ | Spec / Frontend     | §5.16     | UI 採用判定 PASS（Gate 3 と同時判定可）                                |
| W13       | Optuna penalty Hard（α=0.20）                       | portfolio_optimizer | §5.4      | 思想と数値の最終決闘。撤回 or 採用を合議                              |
| W13–W14   | Decision 配線 Shadow → Stage 2                      | Decision            | §5.5      | 4 週 Shadow で ROI 改善                                                |
| W14       | race-meta 層を Decision 層から読む                  | Decision (race-meta)| §5.9      | DECISION READ 01 / 02 のスコア寄与確認                                 |
| W15       | Decision Stage 2 → Stage 3（本番起動）の合議        | Decision            | §5.5      | 4 条件すべて満たすこと（§5.5.4）                                       |
| W15–W16   | PL Portfolio 移植 Phase A（独立近似と切替可能に）   | Portfolio           | §5.14     | 計算時間 ≤ 現行 × 1.3                                                  |
| W16       | 四半期合議: ロードマップ完走判定 + 次四半期計画     | 合議                | §10       | 全 Gate 通過 → アーカイブ手順（§11.3）                                |
| **▸ W16** | **Gate 4: Decision 本番起動 + PL 通過判定**         | —                   | —         | `decision_score_threshold > 0` 本番、PL 計算時間制約遵守               |

### 7.3 ロードマップの中止条件（Rollback / Vol.IV §08）

| 段階               | 中止条件                                          | 対応                                                                                  |
| ------------------ | ------------------------------------------------- | ------------------------------------------------------------------------------------- |
| Gate 1 失敗 1 回   | —                                                 | 当該タスクを research レーンに戻す。ロードマップ続行。                                |
| Gate 1 失敗 2 連続 | —                                                 | 計画全体を見直し。§5 の優先順位を入れ替える。                                         |
| Gate 1 未達        | —                                                 | `staking_mode` を `fixed` に戻し、auto-halt のみ残す。Optuna penalty α を半減。       |
| Gate 2 未達        | Zone × KL の Brier 劣化が継続                     | signed KL を Portfolio から外す（Decision のみで読む）。Zone 境界を合議で見直し。     |
| Gate 3 未達        | 暗黙知の SHAP 方向が意図と逆転                    | 該当特徴量を撤回（§9 思想ロールバック）。Layer1 学習列から除去。                      |
| Gate 4 未達        | Decision 本番起動で false negative > 5%           | Decision を Stage 2 に戻し、`decision_score_threshold` を 0 に戻す。次四半期で再評価。 |
| P16 UI 起因の誤発注/誤見送り | Frontend v0.1 リリース後の運用で UI 起因の誤判定が発生 | 該当 UI を v0.1 へ即時巻き戻し、`decision_score` の本番裏側評価を継続する（バックエンド側の規律は維持）。 |
| 4 ゲート全敗       | —                                                 | 本ロードマップ全体を中止。§7.4 の致命度高項目（P-H1〜P-H3）のみ別線で継続。           |

### 7.4 既存システムへの並走是正項目（Doctrine 整合と独立）

#### P-H1 — 思想と数値の宙吊り（深刻度: 高）

- **症状**: 本番 `w_exacta=0.290`（馬単首位）と `w_quinella=0.130`（馬連 4 位）が、`strategy-and-roadmap.md` の「中穴党向け（馬連・三連複中心）」の説明と逆向き。
- **是正**: §5.4 doctrine_penalty 注入。「現行を否定せず、暴走を防ぐ」。
- **完了判定**: W2 Baseline → W3-W4 Soft の Gate 1 通過。

#### P-H2 — `configs/backtest/` の TOML 数膨張（深刻度: 高）

- **症状**: `configs/backtest/` 配下に 200+ TOML。長大ファイル名・日付付き派生が増え続けている。
- **是正**:
  1. `configs/backtest/_archive/<yyyymm>/` ディレクトリへの月次アーカイブ運用
  2. 「現行採用」TOML への symlink: `configs/backtest/CURRENT_layer1.toml` / `CURRENT_meta.toml`
  3. 非採用 TOML への末尾コメント追記 `# status: archived 2026-MM-DD` を ruff 風 checker で検出
- **完了判定**: W8 で symlink 整備完了。

#### P-H3 — 仕様ドキュメントの巨大化と相互参照の脆さ（深刻度: 高）

- **症状**: `docs/spec/optimization-design.md`（467 行）・`docs/spec/layer1-decision-layer-spec.md`（141 行で改訂履歴 H1〜H32）の中に P0-B.1・T2-8v2・L2c・P42 等の社内コードネームが大量に登場し、相互参照で意味を確定する設計になっている。
- **是正**:
  1. 「現在地ページ」を `docs/CURRENT_STATE.md` に集約（300 行以内）
  2. 履歴 H1〜H32 等は `docs/history/hypothesis-log.md` に移動
  3. spec 本文には「最新の事実」のみ書き、改訂履歴は git log と `docs/history/` に委譲
- **完了判定**: 別線で進める（本ロードマップとは独立）。Doctrine Vol.IV §05 の検証鎖の明示性に資する。

#### P-M1〜P-M5・P-L1〜P-L7（中・低項目）

`docs/history/` のレビュー記録に従って `execution-backlog.md` の P0 外キューで処理する。P-M1（新週で BET=0 が頻発）は §5.13 doctrine_alignment レポートと §5.6 race_type 別 EV 閾値で対処する（**ただし採用ゲート n_bets ≥ 150 を緩めない**）。

## 8. 不変条件と可変条件の境界

Doctrine Vol.IV §08 が定式化した「不変 / 可変」の境界を、本書の同期手順として正本化する。

### 8.1 不変条件（合議でも変えない・Vanguard 自体の定義）

- **全体最適 ⊳ 単体最適の階層**（Vol.V §00-a）: 全体最適（North Star・採用ゲート・停止条件）が上位の不変制約として単体最適を支配する。バランス調整ではない。
- **2 経路統合**（Vol.V §00-a / §06-a 論点）: `single_race_opt` と `long_horizon` の 2 経路は**同一の制約フレーム**（EV ゲート・¼ Kelly・MILP 上限・ガードレール）を参照する。`single_race_opt` だけが独自に制約を緩める実装は禁止。
- **Tenet ii 連続性原理**: クラス分割しない。単一 Layer1 で全クラス学習。Track D を採用しない。
- **Tenet iii σ > α の方針**: 採用ゲートを緩めない。¼ Kelly の上限（kelly_fraction ≤ 0.25）を超えない。
- **Layer1 純粋契約**: 市場由来量（オッズ・人気・インプライド・rank_ratio・signed KL・odds_flow_signed）を学習行列に直接混ぜない。禁止列は増やす方向にのみ更新可。
- **四段論法の不変順序**: 軸 → 相手 → 券種 → 資金。順序逆転は思想破綻。Stage1 / Meta+Joint / Portfolio / Decision のパイプライン構造がこの順序の物理的具現。
- **比喩定数化禁止**: P(ruin)・5 年生存率等の説話的数値をコード定数にしない。
- **DD 4 視点による評価**（Vol.IV §02-a）: ドローダウンは `max_drawdown` 単体ではなく「深さ・長さ・回復速度・閾値」の四側面で読む。これは評価フレームであり、§9.1 ロールバック条件にも反映する。

### 8.2 可変条件（合議で改訂可能）

- **Zone 境界**: 0.25 / 0.60（思想値）。四半期合議で動かしうる。
- **signed KL の `theta_high` / `gamma`**: 0.10 / 2.0（思想値）。同上。
- **各券種の配分上限・下限**: `w_quinella_min` 等の `DOCTRINE_BOUNDS`。合議で動かしうる。
- **採用ゲートの数値（緩めない方向のみ）**: brier_per_zone / ece_per_zone / shap_direction_consistency 等の追加ゲート。
- **Optuna penalty α の上限**: 0.20 を上限とするが、その範囲内での段階運用は合議で動かす。
- **暗黙知特徴量の集合**: 10 種類に固定せず、新規追加・撤回を合議で行う。

## 9. 思想ロールバック手順

Doctrine Vol.IV §08 のロールバック手順を本書の運用手順として正本化する。

### 9.1 ロールバックが起こる条件

以下のいずれかを満たした場合にロールバック手続を開始する。Vol.IV §02-a の DD 4 視点に従い、`max_drawdown` 単体ではなく深さ・長さ・回復速度を併読する。

#### 9.1.1 数値・モデル系条件

- Optuna penalty α の上限到達でも ROI 上昇しない（思想 penalty が数値正本に勝てない）
- Zone 別 Brier 劣化が継続
- SHAP の方向が思想と四半期連続で逆転
- 採用ゲート長期未達（8 週連続）
- 外部条件の構造変化（JRA 控除率変更・新券種導入・レース体系変更）

#### 9.1.2 DD 4 視点条件（Vol.IV §02-a 展開）

`max_drawdown` 単体ではなく次の四つを併読する。**いずれか一つの違反では即時撤回しない**が、二つ以上が同時に発火している場合はロールバック手続を開始する。

| 視点         | 違反条件                                                       | 検出ソース                              |
| ------------ | -------------------------------------------------------------- | --------------------------------------- |
| 深さ         | `max_drawdown < -0.20`（単券種）／ `< -0.30`（複合）            | 週次採用ゲート（既存）                  |
| 長さ         | DD 期間が **連続 8 週**（≒ ½ ロードマップ）を超過               | §5.13 doctrine_alignment 週次レポート   |
| 回復速度     | 回復までの時間が DD 発生からの **3 倍** を超過                 | §5.13 doctrine_alignment 週次レポート   |
| 閾値（設計値）| 採用ゲート閾値そのものを緩める提案が合議に上がっている         | §10 合議事項経由                        |

設計値（閾値）の変更提案が出た時点で、それは「DD が設計を超えた」サインと読み、ロールバック手続を先んじて検討する（§8.2 で「採用ゲートは緩めない方向のみ可変」と明文化）。

#### 9.1.3 UX 系条件（P16 追加）

- Frontend v0.1 リリース後、UI 起因の誤発注・誤見送りが **2 週連続**で発生
- 理由ラベル文言が `guardrail_reasons` キーと整合せず運用者が解釈を誤る事例が報告

### 9.2 ロールバックの 5 ステップ

1. **撤回提案を文書化**: `docs/analysis/evidence/doctrine_rollback_<topic>_<yyyymmdd>.md` に提案を記録。撤回理由・実証データ・再導入条件を明記。
2. **三者合議**: 運用責任者・モデル責任者・思想責任者で合議。撤回案・改訂案・継続案の三案を比較。
3. **段階的撤回**: 撤回が決定したら、Optuna penalty α を段階的に下げる（0.20 → 0.10 → 0.05 → 0）。本番影響を測定。
4. **思想素材集の改訂**: 該当 Vol の該当章を改訂、もしくは「撤回した思想」として記録。改訂前の本書（思想素材集）は `work/archive/` に保存。
5. **撤回後の監視**: 撤回 4 週間・8 週間・12 週間後に、ROI / DD / n_bets の推移を確認。撤回が正しかったかを事後検証。

### 9.3 撤回しない思想（§8.1 不変条件と一致）

Tenet ii 連続性原理・Tenet iii σ > α の方針・Layer1 純粋契約・四段論法の順序・比喩定数化禁止 — これらは撤回するなら Vanguard 自体を再定義することになる。ロールバック対象から除外する。

## 10. 未解決の合議事項

§5 の導入策を進める前に、または各 Gate で、以下を合議で決める必要がある。

| #   | 合議事項                                                                                                  | 本書の推奨                                                                                                              |
| --- | --------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------- |
| 1   | 命名統一（Track A / B / C を採用するか、Stage1 / Meta / Portfolio に統一するか）                          | **後者を推奨**（§6.4）。資料整合性のため翻訳辞書（§11.4）は維持。                                                       |
| 2   | Zone 境界（0.25 / 0.60）・signed KL の `theta_high` / `gamma`・各券種 `DOCTRINE_BOUNDS` の数値             | 初期値は Doctrine Vol.II の思想値を採用。四半期合議で walk-forward 集計に応じて調整。                                  |
| 3   | bankroll 更新ルール（月初・上限 2.0×・下限 0.5× で fixed フォールバック）                                 | §5.1.4 の提案を `operations-guide.md` §X に正本化する合議が必要。                                                       |
| 4   | Defense / Core / Satellite ラベルを `BetType` Enum に追加するか                                           | **保留**（§6.4）。Optuna penalty で同等の規律が実現できるため、命名重複を避ける。                                       |
| 5   | PAT 5 方式翻訳 Pure Function の準備（実発注 API 凍結中）                                                  | **将来のための準備のみ可、本番接続は実発注解凍まで保留**。                                                              |
| 6   | 調教タイム系特徴量（凍結項目）の解凍タイミング                                                            | **§5.8 暗黙知 iii・iv は導入しない**。解凍合議は `docs/guide/strategy-and-roadmap.md`「凍結項目」の改訂と連動。           |
| 7   | A2 棄却項目（`roi_proxy_weight=linear/sqrt`・人気帯 weighted loss）の再挑戦条件                           | **P5-1 異種モデル ensemble 完了まで凍結**を推奨（§6.2.3）。`feature-selection-protocol.md` §6 で明確化。                |
| 8   | Decision 配線の責任分界（`decision_scorer` の本番呼出しを Portfolio / API どちらに置くか）                | **両者共通の `zone.py` / `signed_kl.py` / `plackett_luce.py` / `race_meta.py` モジュールを純粋関数で持ち、両者から import する案**を推奨。 |
| 9   | 中止判定の主体（4 ゲートの判定者）                                                                        | §7.3 の Gate 単位判定を `operations-guide.md` に正本化。4 ゲート全敗 → ロードマップ全体中止。                            |
| 10  | brier_per_zone / ece_per_zone / shap_direction_consistency の採用ゲート追加                                | Gate 2 通過後の四半期合議で正式採否を決定（§8.2 可変条件）。                                                            |
| 11  | 機会損失の意図的受容（§3 受容項目 #16）の運用責任者教育                                                    | §5.12 三段トリアージ装置化と §5.13 doctrine_alignment レポートで「待ち」を制度化。心理規律の文化的育成は四半期合議。   |
| 12  | 思想と数値の最終決闘での仲裁者（Hard α=0.20 で ROI が下がった場合の判定）                                  | **「Optuna 制約注入を Hard まで強めて、それでも数値が勝つなら思想を改訂」**を推奨（Tenet iv）。改訂手順は §9。            |
| 13  | 現在地トレース（§2.5）のレビュー頻度・記録様式                                                              | **四半期合議**で `roi_proxy_corrected` / `max_drawdown` / `n_bets` / 推奨アクション（shrink / hold / expand）の 4 指標を更新。`docs/analysis/evidence/quarter_<yyyy>q<n>_present_position.md` に証跡。 |
| 14  | P16 Operator UX 理由ラベル文言体系・上書き機能の可否                                                       | **理由ラベルは `guardrail_reasons` キーと 1:1 対応**（W5 までに確定）。**上書き機能は本期では実装しない**。仮に実装する場合も `override_reason` 記録を必須化（Vol.V §06-a 論点 #2 への対応）。 |
| 15  | DD 期間・回復時間の閾値（§9.1.2）                                                                          | 初期値: DD 期間 8 週 / 回復時間 DD 発生からの 3 倍。Gate 2 までの walk-forward 集計で見直しの合議を実施する。              |

## 11. 関連ドキュメントの同期方針

### 11.1 本書改訂時の同期先（Vol.V 付録 V-E 正本転記マトリクスに準拠）

本書 §5（採用導入策）の改訂は、以下の正本と同期させる。

| 同期先                                               | 同期トリガ                                                                                | 出典         |
| ---------------------------------------------------- | ----------------------------------------------------------------------------------------- | ------------ |
| `docs/spec/system-design.md`                         | §5.5 Decision 配線の Stage 移行時（§4.4 への記載）                                        | Vol.V §03    |
| `docs/spec/optimization-design.md`                   | §5.4 Optuna penalty の α 段階遷移時（§4 制約条件・§5 リスク制御に追記）                   | Vol.IV §04   |
| `docs/spec/layer1-decision-layer-spec.md`            | §5.5 Decision 列スキーマ拡張時（v0.2 列定義を §2.1 に追記）、§5.11 DecisionInputContract  | Vol.V §04・§05 |
| `docs/spec/methodology-and-metrics.md`               | §5.13 doctrine_alignment・school_classification の指標追加、§5.8 暗黙知 SHAP 監視         | Vol.II §07 末尾 |
| `docs/spec/feature-selection-protocol.md`            | §5.8 暗黙知 10 特徴量の追加、§5.10 敗因タクソノミー 6 値、§5.11 Pre-Off チャネル          | Vol.II §05・§07 |
| `docs/spec/future-work-track.md`                     | §5.4 Optuna penalty 注入の Hard 段階で v2.1 比率と矛盾が出た時（§4.4 と整合確認）         | Vol.V §03    |
| `docs/guide/strategy-and-roadmap.md`                 | §7.1 優先度の変更・§7.3 Rollback 発火時・凍結項目（§10 #6）の改訂時                      | Vol.IV §08   |
| `docs/guide/operations-guide.md`                     | §5.1.4 bankroll 更新ルールの正本化合議完了時・§5.6 race_type 5 分類の本番投入時・§5.7 auto-halt 復帰手順 | Vol.IV §01・§04 |
| `docs/guide/execution-backlog.md`                    | §7.2 ロードマップの各週タスクをキューに分解する時                                         | Vol.V §03    |
| `docs/spec/webui-guide.md`                           | §5.16 P16 Stage 0–4 すべての節目（仕様策定・API スキーマ・UI 採用判定・本番固定）         | Vol.V §06-a  |
| `frontend/` 配下                                     | §5.16 Stage 2 以降の UI 改修・OpenAPI スキーマ同期時                                       | Vol.V §06-a  |
| `configs/portfolio/budget_profile_5000_180000.toml`  | §5.1 ¼ Kelly Stage 移行時（`staking_mode` / `kelly_fraction` の更新）                     | Vol.IV §01   |
| `artifacts/portfolio_opt/best_portfolio_config.toml` | §5.4 Optuna penalty 段階遷移時（penalty 注入後の再最適化結果）                            | Vol.V §03    |
| `configs/layer1_pure/banned_feature_columns.json`    | §5.2 `rank_ratio` 追加、§5.3 `signed_kl` 追加、§5.8 `odds_flow_signed` 追加               | Vol.V §04    |

### 11.2 証跡の配置

各導入策の実装証跡は次の規則で配置する。

| 種別                         | 配置先                                                                         |
| ---------------------------- | ------------------------------------------------------------------------------ |
| Phase ごとのスモーク / Shadow | `docs/analysis/evidence/doctrine_integration_<phase>_<yyyymmdd>.md`            |
| 複数時期リハーサル（層 B）   | `docs/analysis/evidence/doctrine_integration_<phase>_rehearsal_<yyyymmdd>.md` |
| Gate 通過判定（層 A・正式）  | `docs/analysis/evidence/doctrine_integration_gate<n>_<yyyymmdd>.md`            |
| 設計議論                     | `docs/analysis/evidence/doctrine_integration_design_<topic>_<yyyymmdd>.md`     |
| 思想ロールバック             | `docs/analysis/evidence/doctrine_rollback_<topic>_<yyyymmdd>.md`               |
| 大型ログ                     | `artifacts/monitoring/mvp_weekly/<week>.json` の `doctrine_alignment` ブロック |

### 11.3 results-history への要約とアーカイブ手順（W16 完了時）

本書の Gate 1 / Gate 2 / Gate 3 / Gate 4 が確定したときは、`docs/history/results-history.md` §6 に日付付き小節を 1 段落追記する（`.cursor/rules/docs-maintenance.mdc` の節目記録ルールに従う）。

16 週ロードマップが完走（または中止）した時点で、本書は次の手順で `docs/history/` 配下に格納する。

1. §5 採用導入策のうち本番化された項目を §11.1 同期先の正本に転記済みであることを確認する。
2. §7.4 P-H1 〜 P-H3 の是正状況を §11.3 の results-history 追記で確定させる。
3. 本書を `docs/history/doctrine-integration-plan-2026q3.md`（パス末尾の四半期は完走時点に合わせる）に移動する。
4. `work/materials/` 配下の Doctrine 全 5 巻は `work/archive/` には移さず、思想素材集として `work/materials/` に残す（Vol.V §00 が「生きた素材集」と規定）。
5. `work/plan/` 配下に**実行中**の他計画書がない場合は、ディレクトリ自体を削除して整理する。

### 11.4 命名翻訳辞書（Vol.V §07）

Doctrine 側の用語と Vanguard 側の用語の対応表。新規参加者が Doctrine を読むときの参照。

| Doctrine 側用語                | Vanguard 側用語                                       | 整合方針                                                         |
| ------------------------------ | ----------------------------------------------------- | ---------------------------------------------------------------- |
| Layer1（純粋）                 | Stage1 / Layer1 純粋レーン                            | 現行採用。Doctrine の「Layer1」は Vanguard では「Stage1」に対応。 |
| Meta（中継）                   | Meta（Stage2）                                        | 呼称ほぼ一致。市場列追加は `meta_market_column_boundary` で合議。 |
| Decision（市場対峙）           | Decision 層（Shadow / 未配線）                        | 呼称一致。配線は段階的（§5.5）。                                  |
| Track A / Track B / Track C    | Stage1 / Meta / Portfolio                             | 命名は Vanguard 側を採用（§6.4）。                                |
| Track D（新馬独立モジュール）  | —                                                     | 不採用。単一 Layer1 で全クラス学習（Tenet ii）。                  |
| 「主戦場」（Zone B）           | Cell B+（BUY マス）                                   | 「戦場」概念を否定（§6.1）。                                      |
| 絶対人気順位                   | `rank_ratio = popularity / n_horses`                  | Vol.II §02 で改訂済み。                                           |
| Zone A / B / C                 | Zone A / B / C                                        | 命名一致。閾値は `rank_ratio` ベース。                            |
| signed KL                      | `signed_kl`                                           | §5.3 で新規導入。                                                 |
| 6 マス決定マトリクス           | `kl_zone_multiplier`                                  | §5.3 で実装関数として導入。                                       |
| race_type                      | `classify_race_type`                                  | §5.6 で実装。                                                     |
| 敗因タクソノミー               | `loss_reason_taxonomy`                                | §5.10 で実装。                                                    |
| 暗黙知 10 特徴量               | `body_weight_z_3runs` / `jockey_change_direction` 等  | §5.8 で段階導入。                                                 |
| pace_scenario_prob             | race-meta 層出力                                      | §5.9 で実装。                                                     |
| 気配・パドック                 | L1 直接観察（諦める）                                 | L2 で代理（`body_weight_z_3runs` 等）。                           |
| ¼ Kelly                        | `kelly_fraction = 0.25`                               | コード実装済み。本番起動は §5.1。                                 |
| Optuna penalty 注入            | `doctrine_penalty` in `_objective_value`              | §5.4 で実装。                                                     |
| 連敗停止                       | `auto_halt_triggers`                                  | §5.7 で実装。                                                     |
| 採用ゲート三定数               | `roi_proxy_corrected` / `max_drawdown` / `n_bets`     | 既に運用中。緩めない（§8.1）。                                    |
| 検証鎖                         | spec → test → impl → WFwd → Shadow → gate → council → prod → review | §4.4 / §7.3 で実装。                                         |
| 不変条件                       | invariant                                             | §8.1。                                                            |
| 受容地図                       | reception map                                         | §3。                                                              |
| 機会損失の意図的受容           | 三段トリアージ＋ NO_BET 透明化                        | §5.12 で装置化。                                                  |
| 三段トリアージ                 | 参戦圏 / 監視圏 / 除外圏                              | §5.6 で実装。                                                     |
| 控除率の重力                   | （比喩のみ。コードに定数化しない）                    | §6.2.1 / §6.3 で禁止確認。                                        |
| 待てる才能                     | 装置による制度化（NO_BET 三発火源・週次レポート）     | §5.12。                                                           |
| パンチカード比喩・競馬版       | （比喩のみ。コードに定数化しない）                    | §6.3。                                                            |
| PAT 5 方式                     | MILP 点買い（実発注解凍まで保留）                     | §5.15 で保留。                                                    |
| 5 PAT 出力スキーマ             | 翻訳 Pure Function（将来）                            | 合議事項 §10 #5。                                                 |
| 構造的バイアス                 | （監視のみ。コードに定数化しない）                    | §5.13 doctrine_alignment の四半期監視。                           |

### 11.5 正本転記マトリクス（Vol.V 付録 V-E）

本書の各章を正本仕様（`docs/spec/`）のどの文書に転記するかを示す。実装の進行に伴って優先度・転記先が変動しうるため、初期計画として記録する。

| 本書の章                             | 転記先（正本候補）                                  | 転記の優先度 | 出典 Vol      |
| ------------------------------------ | --------------------------------------------------- | ------------ | ------------- |
| §0.3 不変条件                        | `docs/spec/system-design.md`（§3.1 設計原則）       | HIGH         | Vol.I §00     |
| §2 四基底原理採点                    | `docs/spec/system-design.md`（新章）                | HIGH         | Vol.I §01     |
| §3 16 思想項目受容地図               | 本書のまま保持・正本転記しない（素材集と判断）      | —            | Vol.V §01     |
| §4 和解 4 パターン                   | `docs/spec/system-design.md`（新章）                | HIGH         | Vol.V §03     |
| §5.1 P1 ¼ Kelly                      | `docs/spec/optimization-design.md`（§4 / §5）       | HIGH         | Vol.IV §01    |
| §5.2 P2 Zone Doctrine                | `docs/spec/optimization-design.md`（新節）          | HIGH         | Vol.II §02    |
| §5.3 P3 signed KL                    | `docs/spec/optimization-design.md`（新節）          | HIGH         | Vol.II §03    |
| §5.4 P4 Optuna penalty               | `docs/spec/optimization-design.md`（§9 詳細式）     | HIGH         | Vol.V §03     |
| §5.5 P5 Decision 段階配線            | `docs/spec/layer1-decision-layer-spec.md`（§2.1）   | HIGH         | Vol.V §04     |
| §5.6 P6 race_type / 三段スコープ     | `docs/spec/layer1-decision-layer-spec.md`（新節）   | MEDIUM       | Vol.II §04    |
| §5.7 P7 連敗停止                     | `docs/guide/operations-guide.md`（新節）            | HIGH         | Vol.IV §01    |
| §5.8 P8 暗黙知 10                    | `docs/spec/methodology-and-metrics.md`（§4 特徴量辞書）+ `docs/spec/feature-selection-protocol.md` | HIGH         | Vol.II §07    |
| §5.9 P9 race-meta                    | `docs/spec/system-design.md`（新章）                | MEDIUM       | Vol.II §06    |
| §5.10 P10 敗因タクソノミー           | `docs/spec/methodology-and-metrics.md`（§4 / §5）   | MEDIUM       | Vol.II §05    |
| §5.11 P11 Pre-Off                    | `docs/spec/layer1-decision-layer-spec.md`（§3）     | HIGH         | Vol.V §05・Vol.IV §06 |
| §5.12 P12 三段トリアージ             | `docs/guide/operations-guide.md`（新節）            | MEDIUM       | Vol.IV §03    |
| §5.13 P13 doctrine_alignment レポート| `docs/spec/system-design.md`（§6 監視設計）         | MEDIUM       | Vol.IV §07    |
| §5.14 P14 PL Portfolio               | `docs/spec/optimization-design.md`（§4.1）          | MEDIUM       | Vol.I §07     |
| §5.15 P15 PAT 5 方式（将来）         | `docs/spec/api-and-data-contract.md`（将来）        | LOW          | Vol.III §02   |
| §5.16 P16 Operator UX Doctrine       | `docs/spec/webui-guide.md`（新節 Operator UX）      | HIGH         | Vol.V §06-a   |
| §3.0.1 階層構造                      | `docs/spec/system-design.md`（§3 設計原則）         | HIGH         | Vol.V §00-a   |
| §3.0.2 3 制約フレーム                | `docs/spec/system-design.md`（§3 設計原則・別節）   | HIGH         | Vol.IV §04-a  |
| §3.0.3 DD 4 視点フレーム             | `docs/spec/methodology-and-metrics.md`（§5 評価軸） | HIGH         | Vol.IV §02-a  |
| §2.5 現在地トレース                  | `docs/analysis/evidence/quarter_*_present_position.md`（四半期スナップショット） | MEDIUM       | Vol.V §07-a   |
| §8 不変条件 / 可変条件               | `docs/spec/system-design.md`（§3 設計原則）         | HIGH         | Vol.IV §08    |
| §9 思想ロールバック手順              | `docs/guide/operations-guide.md`（新節）            | MEDIUM       | Vol.IV §08    |
| §11.4 翻訳辞書                       | `docs/spec/glossary.md`（新規）または `docs/README.md` | LOW          | Vol.V §07    |

### 11.6 転記の規律（Vol.V 付録 V-E）

転記は機械的なコピーではない。本書（実装計画書）の語彙を、正本仕様（実装契約）の語彙に翻訳する作業である。次の規律を守る。

- **具体値は正本にしか書かない**: `theta_high` / `gamma` / `kelly_fraction` の具体値は、正本仕様にのみ記述する。本書には方向性と理由のみ。
- **説話的比喩は思想素材集にしか書かない**: 「P(ruin)」「5 年生存率」「諦める」「待てる才能」のような比喩は、Doctrine（`work/materials/`）にのみ残す。正本には実証的閾値と契約のみ。
- **引用関係を保つ**: 正本が Doctrine の章を参照するときは「vanguard_doctrine_volN_*.html §M」のような形で出典を明示する。
- **正本側の同期**: Doctrine が改訂されたら、転記済みの正本も四半期合議で同期する。古い記述が残らないように注意する。

## 12. 改訂履歴

| 日付       | 内容                                                                                                                            |
| ---------- | ------------------------------------------------------------------------------------------------------------------------------- |
| 2026-05-24 | v2.0 初版。`work/materials/` 配下の Vanguard 思想書 全 5 巻（vol1 認識編〜vol5 統合編）を出典として完全に書き直した。前版（v1.0、Vol.01–Vol.04 + Doctrine Treatise・アライメントレビュー由来）を上書き保存した。 |
| 2026-05-25 | v2.1 改訂。Vol.IV / Vol.V に追加された 6 つの新節（Vol.IV §02-a DD 4 視点・§02-b 期待値選別・§04-a 3 制約／Vol.V §00-a 階層構造・§06-a Operator UX Doctrine・§07-a 現在地トレース）を同期反映。§0.3 不変条件に「全体最適 ⊳ 単体最適」を追加し 7 原則化。§3.0 受容地図の前提を新設（階層構造・3 制約・DD 4 視点）。§3.1 受容地図に #17 Operator UX Doctrine を追加、§5.16 P16 段階導入を新設。§7 ロードマップに W5–W11 並走で P16 を組み込み、§8 不変条件に「階層」「2 経路統合」「DD 4 視点」を追加。§9.1 ロールバック条件を 3 系統（数値・DD 4 視点・UX）に再構成。§10 合議事項に #13–#15 を追加。§11.1 同期先に `docs/spec/webui-guide.md` と `frontend/` を追加、§11.5 転記マトリクスに新節 6 つを追加。 |
