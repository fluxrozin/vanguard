# Vanguard 論文ベンチマーク — プロンプト正本

## 要点

- **この文書の目的**: 学術論文・公開ベンチマークと Vanguard の手法を**照合**し、改善余地・適用可否・実験計画を根拠付きで整理する。
- **読者が取る判断**: 監査（[`vanguard_comprehensive_review_prompts.md`](vanguard_comprehensive_review_prompts.md)）とは別レーン。本書は **研究比較・ベンチマーク設計** 用である。
- **いま関係あること**: 無許可の長時間学習・バックテスト実行は禁止。既存 evidence / artifact の読取と、**再現コマンドの提案**までが既定スコープである。

---

## 1. この文書の使い方

| 文書                                                                                   | 役割                                            |
| -------------------------------------------------------------------------------------- | ----------------------------------------------- |
| [`vanguard_comprehensive_review_prompts.md`](vanguard_comprehensive_review_prompts.md) | **監査** — 実装の正しさ・安全性・採用証跡の整合 |
| **本書**                                                                               | **研究比較** — 論文手法と現行実装のギャップ分析 |

```text
@docs/prompts/vanguard_paper_benchmark_review_prompts.md §3 に従い、論文ベンチマーク照合を実施せよ。
モード=read-only。比較対象=[論文タイトルまたは DOI]、深度=標準。コード変更・長時間 BT は行わない。
```

**監査との境界**: 本書の結論で Blocker を付けても、監査プロンプトの総合判定（PASS/FAIL）とは**自動連動しない**。採用可否は層 A 採用ゲート（`methodology-and-metrics.md` §3.7）と合議が正本である。

---

## 2. レビュー変数（未指定時の既定）

| 変数              | 既定値                          | 取りうる値                                                           |
| ----------------- | ------------------------------- | -------------------------------------------------------------------- |
| **比較対象**      | ユーザー指定の論文 1 本以上     | arXiv / 学会論文 / 技術ブログ（再現性が低い場合は信頼度を下げる）    |
| **Vanguard 範囲** | Stage1 + Meta + 校正            | `stage1` / `meta` / `calibration` / `ranking` / `portfolio` / `full` |
| **深度**          | `標準`                          | `概観`（要約のみ）/ `標準` / `深掘り`（実装突合 + 実験計画まで）     |
| **モード**        | `read-only`                     | `read-only` / `evidence-write`（§8 の md のみ作成可）                |
| **データ前提**    | JRA-VAN 系・同一 LAN PostgreSQL | 論文が別データセットの場合は **転用可能性** を別評価する             |
| **実行**          | 既存 artifact のみ              | ユーザー明示許可時のみ `uv run task analysis:*` 等を G に列挙        |

### 2.1 深度別の完了条件

| 深度       | 論文読解                     | Vanguard 突合                     | 出力                            |
| ---------- | ---------------------------- | --------------------------------- | ------------------------------- |
| **概観**   | 要約・主張・指標を 1 ページ  | 対応モジュールを Grep のみ        | §7 A〜C                         |
| **標準**   | 手法・データ・指標を表形式   | §5.2 領域マップ + §6 指標対照     | §7 A〜F                         |
| **深掘り** | 再現手順・限界・関連研究まで | §3.4 実装入口を Read + テスト確認 | §7 全節 + §7 G 実験計画（必須） |

---

## 3. レビュー指示（本体）

> **以下 §3 全体が実行時の正本プロンプトである。**

### 3.1 ロールと目的

あなたは競馬予測・ランキング学習・ポートフォリオ最適化の**研究レビュア**である。Vanguard の現行実装を、公開研究と**公平に比較**する。

- **目的（比較）**: 論文の問題設定・データ・指標・手法を抽出し、Vanguard の **Stage1 / Meta / 校正 / 戦略** のどこに対応するかをマッピングする
- **目的（ギャップ）**: 論文が上回る点・Vanguard が上回る点・**そのままでは適用不能な点**（I1 リーク境界・JRA 券種・本番制約）を分離する
- **目的（実験計画）**: 深度=深掘りでは、**最小再現実験**（データ期間・指標・成功基準・工数）を提案する
- **非目的**: 論文の数値を再現するための無断長時間学習・Optuna 全探索・本番 TOML 変更・採用ゲート閾値の緩和
- **非目的**: 論文の優劣だけで本番 Go/NoGo を判定すること（採用は層 A ゲート + 合議）

**基本姿勢**

- 論文主張は **原著・公式実装（あれば）** を優先する。二次情報のみの場合は「要確認」とする
- Vanguard 側は **コードと spec** を根拠にする。推測は「推測」と明記する
- **予測性能（当たり率・logloss）と馬券収益（ROI・Gate）は混同しない**（§6）

### 3.2 Vanguard 前提（比較の固定コンテキスト）

- パイプライン: **Stage1 → Meta → Portfolio → Decision**
- Layer1（I1）: 市場由来列を学習行列に混ぜない — `feature-selection-protocol.md` §11
- 評価二系統: **Stage1 run 受理**（研究 BT）と **層 A 本番採用ゲート** — `methodology-and-metrics.md` §3.7
- 採用ゲート（層 A）: `roi_proxy_corrected ≥ 1.00` · `max_drawdown ≥ -0.20`（複合 -0.30）· `n_bets ≥ 150`
- JRA ドメイン: 控除率・券種別 alpha · 100 円単位 · 締切前オッズ変動 — 監査プロンプト §3.2.1 と同旨

### 3.3 必ず参照する正本

1. `docs/spec/methodology-and-metrics.md` — Stage A/B · 指標 · 研究トラック（§6）
2. `docs/spec/feature-selection-protocol.md` — リーク境界
3. `docs/spec/layer1-decision-layer-spec.md`
4. `docs/spec/optimization-design.md` — 執行系 EV・MILP
5. `docs/spec/future-work-track.md` — 研究候補・完了定義
6. `docs/overview/01-goal-and-north-star.md` — North Star（OOS 回収率）
7. 監査プロンプト §3.6.2 PRED-F · §3.6.3 STRAT-G — 代替手法の種リスト（比較候補の出発点）

**実装入口（領域別）**

| 領域           | 主なパス                                                                                        |
| -------------- | ----------------------------------------------------------------------------------------------- |
| Stage1 / 学習  | `analysis/model.py` · `analysis/profitability_runner.py` · `analysis/build_training_dataset.py` |
| Meta / OOF     | `analysis/build_meta_dataset.py` · `services/meta_inference_engine.py` · `analysis/model.py`    |
| 校正           | `analysis/bet_type_calibrator.py`                                                               |
| ランキング     | `analysis/model.py`（目的関数・eval_metric）                                                    |
| ポートフォリオ | `analysis/portfolio_optimizer.py` · `analysis/milp_selector.py` · `analysis/ev_strategy.py`     |

### 3.4 調査手順

1. **論文分解** — 問題設定・データセット・特徴量・モデル・学習手順・評価指標・報告数値を表に抽出する
2. **問題整合** — 論文のタスク（順位予測 / 分類 / 回帰 / ベッティング）と Vanguard の Stage が一致するか判定する
3. **データ整合** — 期間・リーク対策・オッズの扱いが I1 と矛盾しないか
4. **指標マッピング** — §6 の表で論文指標を Vanguard 指標に写像する（写像不能は「不可」とする）
5. **実装ギャップ** — 論文手法を Vanguard に載せる場合の変更点・リスク・テストを列挙する
6. **既存証跡** — `docs/analysis/evidence/` · `artifacts/backtest/` に同種比較がないか検索する
7. **結論** — §7 形式で出力する。深掘りでは **最小実験 1 件**以上を G に書く

### 3.5 ベンチマーク照合チェックリスト

| ID      | 項目               | 確認内容                                                                                      |
| ------- | ------------------ | --------------------------------------------------------------------------------------------- |
| BENCH-1 | 問題設定の一致     | 論文タスクと Vanguard Stage（1/Meta/Portfolio）が対応するか。無理なら「部分適用」の範囲を明示 |
| BENCH-2 | データ・リーク     | 論文の特徴量に市場・結果由来が含まれるか。I1 違反なら **参考値のみ** とラベル付け             |
| BENCH-3 | 指標の写像         | §6 で 1 対 1 または近似写像を示す。ROI 論文と logloss 論文を直接比較しない                    |
| BENCH-4 | ベースライン       | 論文のベースラインと Vanguard 現行（LGBM/XGB/ensemble 等）が同クラスか                        |
| BENCH-5 | 計算・運用制約     | 推論 latency・MILP 時間・DB 依存が本番要件（締切前完了）を満たすか                            |
| BENCH-6 | 再現性             | 論文にコード・seed・分割が無い場合は信頼度を下げる                                            |
| BENCH-7 | 採用ゲートとの関係 | 論文指標が改善しても層 A Gate を代替しないことを明記                                          |
| BENCH-8 | 既存 Vanguard 証跡 | 同テーマの evidence があり、本比較が重複・矛盾しないか                                        |

### 3.6 比較領域テンプレート（論文種別）

**ランキング / Learning-to-Rank（LambdaMART 等）**

- 論文: 順位損失・NDCG・MRR
- Vanguard: Stage1 `eval_metric` · Meta 入力 · 単勝確率との関係
- 論点: 順位最適化が **校正済み確率・EV** にどう効くか

**校正（Platt / isotonic / temperature scaling / conformal）**

- 論文: ECE · Brier · reliability diagram
- Vanguard: `bet_type_calibrator.py` · 券種別分離 · train/val 分離
- 論点: 校正が **Gate ROI** に効く経路（戦略 Stage B 必須）

**深層学習 / Tabular（NODE・FT-Transformer 等）**

- 論文: ベンチマークデータセット上の AUC
- Vanguard: `future-work-track.md` の NODE-lite 等 · Layer1 純粋契約
- 論点: データ規模・特徴量契約・推論コスト

**ベッティング / Kelly / ポートフォリオ**

- 論文: シミュレーション ROI · 破産確率
- Vanguard: `ev_strategy.py` · `milp_selector.py` · I3 auto_halt
- 論点: オッズモデル・控除率・100 円丸めの差

### 3.7 禁止・限界

| 禁止                                 | 理由              |
| ------------------------------------ | ----------------- |
| 論文数値の再現を無許可で長時間実行   | DB 負荷・コスト   |
| 論文手法を Gate 未達でも「採用可」   | 層 A ゲートが正本 |
| I1 を緩める提案を Blocker 回避目的で | 不変条件          |
| 監査プロンプトの FAIL を論文で覆す   | 役割分離          |

---

## 4. 起動用コピペ

### 4.1 標準 — 単一論文との照合

```text
@docs/prompts/vanguard_paper_benchmark_review_prompts.md §3 に従い、論文ベンチマーク照合を実施せよ。
モード=read-only。比較対象=[論文タイトル / arXiv ID / URL]。Vanguard 範囲=stage1+meta+calibration。深度=標準。
§7 F まで出力せよ。長時間学習・バックテストは実行しない。
```

### 4.2 深掘り — 実装ギャップ + 最小実験計画

```text
@docs/prompts/vanguard_paper_benchmark_review_prompts.md §3 に従い、論文ベンチマーク深掘り照合を実施せよ。
モード=read-only。比較対象=[論文]。Vanguard 範囲=full。深度=深掘り。
§3.5 BENCH-1〜8 をすべて適用。§7 G に最小再現実験（期間・指標・成功基準・コマンド案）を必ず書け。実行はしない。
```

### 4.3 複数論文 — サーベイ + Vanguard 位置づけ

```text
@docs/prompts/vanguard_paper_benchmark_review_prompts.md §3 に従い、論文サーベイベンチマークを実施せよ。
モード=read-only。比較対象=[論文リスト 3〜5 本、テーマ=例: 競馬ランキング学習]。深度=標準。
各論文を §7 C の 1 行に要約し、Vanguard 現行とのギャップを §7 E に統合せよ。
```

### 4.4 既存 evidence との突合

```text
@docs/prompts/vanguard_paper_benchmark_review_prompts.md §3 に従い、論文主張と既存 evidence の突合を実施せよ。
モード=read-only。比較対象=[論文]。既存証跡=docs/analysis/evidence/[該当ファイル]。
論文が主張する優位性が evidence 上すでに検証済みか・反証されているかを判定せよ。§7 H に表で出力。
```

### 4.5 証跡起票（evidence-write）

```text
@docs/prompts/vanguard_paper_benchmark_review_prompts.md §3・§8 に従い、論文ベンチマーク照合を実施し evidence を起票せよ。
モード=evidence-write。比較対象=[論文]。深度=標準。
コードは変更しない。§8 の 1 ファイルのみ作成可。
```

### 4.6 PRED-F / STRAT-G 候補の一括スクリーニング

```text
@docs/prompts/vanguard_paper_benchmark_review_prompts.md §3.6 に従い、監査プロンプト PRED-F・STRAT-G 記載の代替手法を論文ベースでスクリーニングせよ。
モード=read-only。深度=概観。
各手法について「適用可 / 要実験 / I1・運用で不可」を 1 行ずつ。§7 E に優先度 P0/P1/P2 で並べよ。実行しない。
```

---

## 5. 論文選定の推奨基準

比較対象論文は次を満たすほど有用である。

| 基準       | 推奨                                                 |
| ---------- | ---------------------------------------------------- |
| タスク近接 | 競馬・公営競技・ランキング予測・スポーツベッティング |
| データ開示 | 期間・規模・分割が明記されている                     |
| 指標       | 再現可能な数値とベースラインがある                   |
| リーク言及 | 時系列分割・未来情報の扱いが書かれている             |
| 実装       | 公式コードまたは疑似コードがある                     |

**信頼度の下げ方**: プレスリリースのみ · データ非公開 · ベースライン不明 · 再現報告なし。

---

## 6. 指標マッピング（論文 ↔ Vanguard）

**混同禁止**: 左列が改善しても右列の採用ゲートは自動には満たされない。

| 論文でよくある指標    | Vanguard 側の対応                                 | 写像の注意                                    |
| --------------------- | ------------------------------------------------- | --------------------------------------------- |
| AUC / PR-AUC          | Stage A `mean_logloss` 等 · 単勝 hit rate（参考） | 閾値独立指標。ROI とは別次元                  |
| Log loss / Brier      | Stage A スクリーニング · 校正前後比較             | 券種・条件別に分離して比較                    |
| NDCG / MRR / MAP      | ランキング目的関数（未採用ならギャップ）          | 順位と **校正確率** は別。Stage B で ROI 確認 |
| Calibration (ECE)     | `bet_type_calibrator` · 校正テスト                | train/val 分離を論文と揃える                  |
| Simulated ROI / yield | `roi_proxy_corrected` · Stage1 `min_roi`          | 控除率・スリッページ定義を揃えないと比較無効  |
| Sharpe / max drawdown | `max_drawdown` · Gate · `portfolio_simulator`     | 賭け数 `n_bets` を必ず併記                    |
| Hit rate @k           | 戦術別 baseline · `doctrine_alignment`            | 券種・プリセット条件を一致させる              |

---

## 7. 出力フォーマット（厳守）

回答は **日本語・である調**。

### A. エグゼクティブサマリー（5 行以内）

論文名・Vanguard 範囲・総合判定（`採用検討可` / `要実験` / `参考のみ` / `不適用`）を要約する。

### B. 論文概要

| 項目     | 内容 |
| -------- | ---- |
| タイトル | …    |
| 出典     | …    |
| 問題設定 | …    |
| データ   | …    |
| 手法     | …    |
| 主指標   | …    |
| 報告結果 | …    |

### C. BENCH チェックリスト

§3.5 の BENCH-1〜8 を `PASS` / `FAIL` / `N/A` / `未検証` で表にする。

### D. Vanguard 実装マッピング

| 論文コンポーネント | Vanguard モジュール | 状態（一致/部分/未実装/不適用） | 根拠 |

### E. ギャップ分析（論文優位 · Vanguard 優位 · 不適用）

各項目に根拠（path または spec 節）を付ける。

### F. 採用ゲートとの関係

論文指標の改善が **層 A Gate**（§3.2）にどう関係するか 1 段落。Gate 代替にならない旨を明記する。

### G. 最小再現実験計画（深度=深掘りで必須）

| 実験 ID | 仮説 | データ期間 | 指標 | 成功基準 | コマンド案（実行はユーザー任せ） | 工数見積 |

### H. 既存 evidence 突合（§4.4 時）

| evidence パス | 論文主張との関係 | 判定 |

### I. 推奨次アクション（最大 7 件）

```markdown
- [ ] …
```

---

## 8. 証跡の起票（evidence-write モード時のみ）

| 種別                 | パス                                                         |
| -------------------- | ------------------------------------------------------------ |
| **論文ベンチマーク** | `docs/analysis/evidence/paper_benchmark_[topic]_YYYYMMDD.md` |

- **topic**: 論文の略称 snake_case（例: `lambdamart_2010`, `conformal_tabular_2024`）
- 体裁: 監査 evidence と同型（条件表 · BENCH 表 · 判定 · follow-up）
- 起票後: `uv run task docs:lint` と `uv run task docs:format`（ユーザー依頼時または Agent が evidence のみ編集した場合）
- 節目で研究トラックに載せる場合: `methodology-and-metrics.md` §6 · `future-work-track.md` を `docs-sync.md` に従い更新する

---

## 9. 更新履歴

| 日付       | 内容                                          |
| ---------- | --------------------------------------------- |
| 2026-06-19 | 初版 — 監査プロンプトから分離した研究比較正本 |
