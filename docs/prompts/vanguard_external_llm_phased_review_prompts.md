<!-- markdownlint-disable MD025 -->

# Vanguard 外部LLM向け 段階的レビュープロンプト集

## 目的

このファイルは、競馬予測システム **Vanguard** を外部LLMに段階的レビューさせるためのプロンプト集である。

レビュー目的は、単なるコードスタイル確認ではなく、以下の重大問題を検出することである。

- バグ
- 論理的破綻
- アルゴリズム上の不整合
- 仕様との矛盾
- テストの穴
- データリーク
- 評価妥当性・統計的妥当性の破綻
- データ品質・前処理品質の問題
- 再現性・監査可能性の不足
- 仕様正本管理の破綻
- 運用安全性・フェイルセーフ不足
- 資金管理・破産リスク
- API・UIの誤認リスク
- セキュリティ・秘密情報管理
- 可観測性・ログ・原因追跡不足
- パフォーマンス・締切耐性不足
- 保守性・拡張性の問題
- Cursor / LLM開発プロセス品質の問題
- ドキュメント整合性の問題
- CI/CD・デプロイ安全性の問題

---

## 使い方

外部LLMには、以下の順番でプロンプトを投げる。

1. `00_事前確認プロンプト`
2. `01_Cursorルール監査`
3. `02_仕様正本・不変条件監査`
4. `03_データリーク・データ品質監査`
5. `04_勝馬予測ロジック監査`
6. `05_馬券購入戦略・資金管理監査`
7. `06_評価妥当性・再現性監査`
8. `07_API・UI・運用安全性監査`
9. `08_テスト・CI/CD・保守性監査`
10. `09_統合レビュー・最終判定`

各フェーズでは、外部LLMに **Markdownファイルとしてレビュー結果を作成させる**。

外部LLMがファイル添付・ダウンロードリンク生成に対応している場合は、指定ファイル名で `.md` ファイルを作成させる。
ファイル作成に対応していない場合は、指定ファイル名を明記したうえで、Markdown本文をコードブロックで返させる。

---

## 全フェーズ共通ルール

各フェーズのプロンプトには、必要に応じて以下の共通ルールを含める。

```text
モード=read-only。
コード、設定、テスト、ドキュメント、Cursor rules、コミット履歴は一切変更しない。
大規模バックテスト、新規学習、長時間のOptuna探索、本番DBへの書き込み、本番APIへの変更は実施しない。
判断は添付ZIP内のコード、設定、テスト、docs、Cursor rules、既存 evidence / artifacts / reports に基づけ。

レビューでは、根拠ファイル、関数名、クラス名、設定名、可能なら行番号を必ず示せ。
推測は推測と明記せよ。
未確認事項は未確認と明記せよ。
根拠のない断定は禁止。

重要:
- 勝馬予測ロジックと馬券購入戦略を混同しないこと。
- 評価結果が良く見えても、データリーク・評価設計・資金管理・運用安全性・Cursorルールが破綻していれば本番昇格不可と判定すること。
- 「テストが通る」ことと「仕様として正しい」ことを混同しないこと。
- 修正コードは原則不要。レビュー結果、修正方針、最小確認テストを提示せよ。

重大度分類:
- Blocker: 評価不能、本番不可、データリーク、資金毀損、仕様正本破綻、採用判定無効化につながる問題
- Major: 本番リスク、アルゴリズム誤り、API契約違反、運用事故、重要テスト不足につながる問題
- Minor: 保守性、命名、軽微なドキュメント不整合、軽微なUX問題
- Nit: 表記ゆれ、軽微な改善提案

各フェーズのレビュー結果は、指定されたファイル名の Markdown ファイルとして出力せよ。
ファイル作成に対応していない場合は、指定ファイル名を先頭に書き、Markdown本文をコードブロックで返せ。
```

---

# 00\_事前確認プロンプト

## 出力ファイル

`00_vanguard_review_package_inventory.md`

## プロンプト

```text
添付ZIPは Vanguard 競馬予測システムのレビューパッケージである。

まずZIPを展開し、ルートの `REVIEW_PACKAGE.json` を読んで、以下を確認せよ。

- git_ref
- profile
- path_count
- generated_at / created_at 相当の情報
- limitations
- 含まれる主要ディレクトリ
- 含まれないもの、またはレビュー上の制約

次に、レビューに重要そうな以下のファイル群を一覧化せよ。

- `.cursor/rules/**/*.mdc`
- 仕様・設計docs
- レビュー用prompts
- backend / frontend / tests の主要ファイル
- evidence / artifacts / reports 相当のファイル
- CI/CD設定
- 設定ファイル

この段階では深いレビューは不要である。
以後の段階的レビューで何を読むべきかを整理せよ。

モード=read-only。
コード、設定、テスト、ドキュメントは変更しない。

出力は Markdown ファイル `00_vanguard_review_package_inventory.md` として作成せよ。

出力形式:

# Vanguard Review Package Inventory

## 1. パッケージ概要
- git_ref:
- profile:
- path_count:
- generated_at:
- limitations:

## 2. 主要ファイル一覧
### 2.1 Cursor rules
### 2.2 仕様・設計docs
### 2.3 backend
### 2.4 frontend
### 2.5 tests
### 2.6 evidence / artifacts / reports
### 2.7 CI/CD・設定

## 3. レビュー上の制約

## 4. フェーズ別に読むべきファイル候補
| フェーズ | 読むべきファイル | 理由 |

## 5. 初期リスク仮説
この段階で深掘りすべきと考えられるリスクを箇条書きで示せ。
根拠が弱い場合は「仮説」と明記せよ。
```

---

# 01_Cursorルール監査

## 出力ファイル

`01_vanguard_cursor_rules_review.md`

## プロンプト

```text
Vanguard は Cursor で開発されている。
添付ZIP内の `.cursor/rules/**/*.mdc` を、Vanguard 開発用 Cursor ルールとして厳格に監査せよ。

目的は、コード本体のレビューではなく、Cursor が今後の実装・修正・テスト作成・ドキュメント更新を誤誘導しないかを検出することである。

モード=read-only。
ファイルは変更しない。
レビュー対象は `.cursor/rules/**/*.mdc` と、必要に応じてそれらが参照する docs の正本のみとする。

確認事項:

1. `.mdc` 形式
- frontmatter の `description`, `globs`, `alwaysApply` が妥当か。
- `globs` が実際の対象ファイルにマッチするか。
- `alwaysApply: true` が過剰でないか。
- 旧 `.cursorrules` が存在する場合、現行ルールと矛盾しないか。

2. ルールの適用範囲
- 常時適用すべきでない重いルールが `alwaysApply: true` になっていないか。
- 特定領域向けルールが過広範囲の `globs` で不要に適用されていないか。
- 重要な領域にルールが適用されない抜けがないか。
- backend / frontend / tests / docs / scripts / migration / infra で必要なルールが過不足なく分離されているか。

3. ルール同士の矛盾
- `general.mdc`, `plain-language-responses.mdc`, `plain-language-docs.mdc`, `overview-docs.mdc`, `docs-sync.mdc`, `quality-cycle.mdc`, `security.mdc`, `test-writing.mdc`, `test-fixture.mdc`, `error-handling.mdc` などの間に矛盾がないか。
- 「平易な説明」ルールが、専門的なアルゴリズム監査や実装精度を損なう形で効いていないか。
- 文体ルールが UI文言、エラーメッセージ、コードコメント、docstring に不適切に波及していないか。

4. Vanguard 固有不変条件との整合
以下を Cursor ルールが守らせる設計になっているか確認せよ。
- Layer1 に市場由来列、確定オッズ、払戻、人気、結果由来特徴を混ぜない
- banned feature guard を迂回しない
- Stage1 / Meta / Portfolio / Decision の責務を混同しない
- EV = pred_proba × capped_odds × alpha − 1 を勝手に変えない
- Kelly、MILP、100円丸め、予算縮小、払戻計算の順序を勝手に変えない
- adoption gate 未達を本番候補扱いしない
- auto_halt を staking_mode や tactic の直接変更に使わない
- PLAY廃止後の旧ルート・旧データを復活させない

5. AI誤誘導リスク
- テストを通すために仕様を緩める余地がないか。
- モック過多、skip/xfail、弱いassertionを助長していないか。
- 長時間処理や本番DB操作をCursorが勝手に実行しうる記述がないか。
- ドキュメント更新を優先して実装不整合を隠す構造になっていないか。
- 「正本」が複数あり、Cursorがどれを信じるべきか曖昧になっていないか。

6. 不足ルール
Vanguardの性質上、追加すべきCursorルールを提案せよ。
特に以下の不足を確認せよ。
- データリーク禁止
- Layer責務分離
- EV/Kelly/MILP
- 払戻・的中判定
- adoption gate
- API契約同期
- DB migration
- 本番運用・auto_halt
- テスト最小要件
- 禁止操作

出力は Markdown ファイル `01_vanguard_cursor_rules_review.md` として作成せよ。

出力形式:

# Cursor Rules Review

## A. 総合判定
PASS / PASS with follow-ups / FAIL

## B. Blocker / Major / Minor / Nit
各指摘について以下を示せ。
- ID
- 重大度
- 問題名
- 該当ファイル
- 問題の内容
- なぜ危険か
- 推奨修正
- 最小確認方法

## C. ルール別レビュー表
| ファイル | intended scope | actual scope | activation | 問題 | 影響 | 推奨修正 | 優先度 |

## D. alwaysApply 監査
`alwaysApply: true` のルールを全件評価せよ。

## E. globs 監査
`globs` 付きルールを全件評価せよ。

## F. ルール間矛盾
矛盾するルールの組み合わせを示せ。

## G. 不足している `.mdc` 提案
追加すべきファイル名、frontmatter案、本文要約を示せ。

## H. Cursor ルール起因で起こりうる危険な誤実装トップ5
コードスタイルではなく、競馬予測・馬券戦略・評価妥当性を壊すものを優先せよ。
```

---

# 02\_仕様正本・不変条件監査

## 出力ファイル

`02_vanguard_spec_invariants_review.md`

## プロンプト

```text
Vanguard の仕様正本、設計ドキュメント、不変条件を監査せよ。

目的は、実装レビューに入る前に「何が正しい仕様なのか」「どのドキュメントを正本とすべきか」「古い仕様が残っていないか」を確定することである。

モード=read-only。
コード、設定、テスト、ドキュメントは変更しない。

レビュー対象:
- docs 配下の仕様・設計・運用・バックテスト関連ドキュメント
- README / prompts / review guides
- `.cursor/rules/**/*.mdc` のうち仕様正本に言及するもの
- API仕様やOpenAPIがあればそれも参照する

確認事項:

1. 仕様正本管理
- docs、README、Cursor rules、コード、テスト、UI表示のうち、どれが正本か明確か。
- 古い仕様が残っていないか。
- PLAY廃止、PRO集約、preset名、adoption gate、auto_halt、EV式などが全ドキュメントで一致しているか。
- レビュー用プロンプト自体が古い仕様を参照していないか。
- 実装が仕様に合わせるのか、仕様が実装に追随するのかが明確か。

2. 中核不変条件
以下の不変条件が明文化され、一貫しているか確認せよ。
- Layer1 に市場由来列、確定オッズ、払戻、人気、結果由来特徴を入れない
- banned feature guard を全学習経路で通す
- Stage1 / Meta / Portfolio / Decision の責務を分離する
- 勝馬予測と馬券購入戦略を混同しない
- EV = pred_proba × capped_odds × alpha − 1
- Kelly / MILP / rounding / budget の順序を勝手に変えない
- adoption gate 未達を本番候補扱いしない
- auto_halt は乗数としてのみ作用し、staking_mode や tactic を直接書き換えない
- PLAY廃止後の旧経路を復活させない

3. 用語・指標の整合
- ROI、回収率、roi_proxy_corrected、hit rate、drawdown、profit、n_bets の定義が一貫しているか。
- 推奨度、信頼度、期待値、勝率、回収率が混同されていないか。
- プリセット名、strategy_mode、single_race_preset、tactic preset、portfolio params の意味が一貫しているか。

4. 仕様の不足
- データ除外条件
- 返還、取消、同着、馬番変更、枠順、締切、確定オッズの扱い
- バックテスト期間の切り方
- 採用ゲート
- 監視・停止条件
- 推奨買い目生成失敗時の挙動
について仕様不足がないか確認せよ。

出力は Markdown ファイル `02_vanguard_spec_invariants_review.md` として作成せよ。

出力形式:

# Spec and Invariants Review

## A. 総合判定
PASS / PASS with follow-ups / FAIL

## B. 正本候補一覧
| ファイル | 役割 | 正本性 | 問題 | 備考 |

## C. 不変条件レビュー表
| 不変条件 | 明文化 | 一貫性 | 実装レビューで要確認の場所 | 判定 |

## D. Blocker / Major / Minor / Nit

## E. 古い仕様・矛盾仕様一覧

## F. 不足している仕様

## G. 次フェーズで重点確認すべき点
```

---

# 03\_データリーク・データ品質監査

## 出力ファイル

`03_vanguard_data_leakage_quality_review.md`

## プロンプト

```text
Vanguard のデータリーク、データ品質、前処理品質を監査せよ。

目的は、予測性能・バックテスト結果・採用判定を無効化しうるデータ上の問題を検出することである。

モード=read-only。
コード、設定、テスト、ドキュメントは変更しない。
大規模バックテスト、新規学習、長時間処理は実施しない。

確認事項:

1. データリーク
- Layer1 学習に市場由来列、確定オッズ、払戻、人気、結果由来特徴が混入していないか。
- banned feature guard が全学習経路で確実に呼ばれているか。
- OOF / walk-forward / train-valid-test の分割に未来情報や同一レース混入がないか。
- キャリブレーションが train / valid / test を混同していないか。
- バッチ特徴量とリアルタイム推論特徴量が一致しているか。
- 結果確定後にしか分からない特徴量が推論時特徴量に混入していないか。

2. データ品質
- 欠損値の扱いが券種・期間・場・距離で偏っていないか。
- 除外レースの条件が妥当か。
- オッズ、払戻、人気、出走取消、除外、同着、返還の扱いが正しいか。
- JVLink由来データとDB保存値にズレがないか。
- race_id / horse_id / ticket_id の一意性が保証されているか。
- 古いデータ形式と新形式が混在していないか。

3. 前処理品質
- missing value imputation が未来情報や全期間統計を使っていないか。
- カテゴリエンコード、スケーリング、集計特徴量がfold外情報を使っていないか。
- 学習時と推論時で特徴量生成順序・型・欠損処理が一致しているか。

4. テスト
- データリークガードのテストが十分か。
- 禁止特徴量が入ったときに確実に失敗するテストがあるか。
- 時系列分割やOOF生成のテストがあるか。
- 取消、返還、同着、欠損、古い形式混在のテストがあるか。

出力は Markdown ファイル `03_vanguard_data_leakage_quality_review.md` として作成せよ。

出力形式:

# Data Leakage and Data Quality Review

## A. 総合判定
PASS / PASS with follow-ups / FAIL

## B. Blocker / Major / Minor / Nit
各指摘について以下を示せ。
- ID
- 重大度
- 問題名
- 該当ファイル・関数・行番号
- 問題の内容
- なぜ評価を壊すか
- 影響範囲
- 推奨修正
- 最小確認テスト

## C. データリーク監査表
| 経路 | 確認内容 | 判定 | 根拠 | 懸念 |

## D. データ品質監査表
| 項目 | 判定 | 根拠 | 懸念 | 追加テスト |

## E. 反証コマンド
重大指摘を確認するための `rg` / `pytest` 等を示せ。
長時間処理やDB前提のものは「任意・要DB」と明記せよ。

## F. 次フェーズで重点確認すべき点
```

---

# 04\_勝馬予測ロジック監査

## 出力ファイル

`04_vanguard_prediction_logic_review.md`

## プロンプト

```text
Vanguard の勝馬予測ロジックを監査せよ。

このフェーズでは、馬券購入戦略、Kelly、MILP、資金配分の詳細は扱わない。
対象は Stage1、Meta、キャリブレーション、推論、fallback、特徴量契約である。

モード=read-only。
コード、設定、テスト、ドキュメントは変更しない。
新規学習、大規模バックテスト、長時間処理は実施しない。

確認事項:

1. レイヤー責務
- Stage1 → Meta → Portfolio → Decision の責務分離が守られているか。
- Stage1 と Meta の入力・出力契約に破綻がないか。
- 勝馬予測の確率と馬券購入判断のEVが混同されていないか。

2. 確率・キャリブレーション
- 確率が [0,1] に収まるか。
- 確率合計、単勝候補、券種別利用の前提が破綻していないか。
- キャリブレーションが train / valid / test を混同していないか。
- calibration model の保存・読込・適用順序が正しいか。
- fallback が静かに誤った予測を返していないか。

3. 特徴量契約
- 学習時特徴量と推論時特徴量が一致しているか。
- 欠損特徴量、型不一致、順序不一致に対して安全に失敗するか。
- banned feature guard が Stage1 / Meta 双方で必要に応じて機能しているか。

4. リアルタイム推論
- バッチ推論とリアルタイム推論で特徴量生成・前処理・モデル適用が一致しているか。
- 推論失敗時に誤って買い目生成へ進まないか。

5. テスト
- Stage1 / Meta の契約テストがあるか。
- 確率範囲、欠損特徴量、型不一致、fallback のテストがあるか。
- キャリブレーションのリーク防止テストがあるか。

出力は Markdown ファイル `04_vanguard_prediction_logic_review.md` として作成せよ。

出力形式:

# Prediction Logic Review

## A. 総合判定
PASS / PASS with follow-ups / FAIL

## B. Blocker / Major / Minor / Nit

## C. レイヤー責務レビュー表
| レイヤー | 入力 | 出力 | 責務 | 判定 | 懸念 |

## D. 確率・キャリブレーションレビュー

## E. 特徴量契約レビュー

## F. fallback安全性レビュー

## G. 不足テスト

## H. 反証コマンド

## I. 次フェーズで重点確認すべき点
```

---

# 05\_馬券購入戦略・資金管理監査

## 出力ファイル

`05_vanguard_betting_strategy_bankroll_review.md`

## プロンプト

```text
Vanguard の馬券購入戦略、EV、Kelly、MILP、資金管理、的中判定、払戻計算を監査せよ。

このフェーズでは、勝馬予測モデルのAUCや予測性能自体は扱わない。
対象は、予測確率を受け取った後の Portfolio / Decision / Bet generation / Staking / Payout / Evaluation logic である。

モード=read-only。
コード、設定、テスト、ドキュメントは変更しない。
大規模バックテスト、長時間最適化、本番DB操作は実施しない。

確認事項:

1. EV式
- EV 式が仕様どおりか。
  EV = pred_proba × (capped_odds × alpha) − 1
- alpha が券種別に妥当か。
- capped_odds、控除率、100円単位、10円単位払戻切り捨て、券種別制約が実装と仕様で一致しているか。
- pred_proba、odds、alpha、EV の単位や意味が混同されていないか。

2. MILP / 最適化
- MILP の目的関数、制約、infeasible時のfallback、soft制約、greedy fallback が論理的に破綻していないか。
- 目的関数が期待利益、リスク、予算、券種配分のどれを最適化しているか明確か。
- infeasible時に危険な買い目を出さず、安全側に倒れるか。

3. Kelly / staking
- Kelly 計算、fractional Kelly、per-ticket cap、race budget、day budget、rounding の順序に誤りがないか。
- `_scale_down_to_budget` などの予算縮小処理が、EV順位や券種配分を不当に壊していないか。
- 高EVだが低確率・高分散の買い目に過大投資しないか。
- 連敗時の縮小、日次・週次・月次の最大投資額が制御されているか。

4. 的中判定・払戻計算
- 単勝、複勝、馬連、馬単、ワイド、3連複、3連単、枠連の的中判定が正しいか。
- 順序あり / 順序なし の扱いが券種ごとに正しいか。
- 重複カウント、取りこぼし、同着、返還、取消の扱いに誤りがないか。
- 払戻計算の単位、丸め、控除、返還が正しいか。

5. auto_halt / adoption gate との関係
- auto_halt が仕様どおり乗数としてのみ作用しているか。
- auto_halt が staking_mode や tactic を直接書き換えていないか。
- adoption gate 未達のものが本番候補扱いされていないか。

6. テスト
- EV、Kelly、MILP、払戻、的中判定、auto_halt、予算縮小のテストが十分か。
- モック過多、skip/xfail、弱いassertionで重要バグを隠していないか。

出力は Markdown ファイル `05_vanguard_betting_strategy_bankroll_review.md` として作成せよ。

出力形式:

# Betting Strategy and Bankroll Review

## A. 総合判定
PASS / PASS with follow-ups / FAIL

## B. Blocker / Major / Minor / Nit

## C. EV式レビュー
| 項目 | 仕様 | 実装 | 判定 | 懸念 |

## D. MILPレビュー

## E. Kelly / staking / budgetレビュー

## F. 的中判定・払戻レビュー
| 券種 | 順序条件 | 的中判定 | 払戻処理 | 判定 | 懸念 |

## G. 資金管理・破産リスクレビュー

## H. 不足テスト

## I. 反証コマンド

## J. 次フェーズで重点確認すべき点
```

---

# 06\_評価妥当性・再現性監査

## 出力ファイル

`06_vanguard_evaluation_reproducibility_review.md`

## プロンプト

```text
Vanguard の評価妥当性、統計的妥当性、再現性、監査可能性、採用ゲートを監査せよ。

目的は、コードが動いているように見えても、バックテストや採用判断が無効化される設計になっていないかを検出することである。

モード=read-only。
コード、設定、テスト、ドキュメントは変更しない。
大規模バックテスト、新規学習、長時間処理は実施しない。
既存の reports / evidence / artifacts / logs がある場合は、その生成条件と整合性を確認せよ。

確認事項:

1. 評価妥当性・統計的妥当性
- バックテスト期間の切り方が妥当か。
- train / valid / test / holdout の役割が混ざっていないか。
- 2025年だけ良く、2026年で崩れるような期間依存を無視していないか。
- n_bets が少なすぎるのに採用判断していないか。
- ROI、回収率、drawdown、hit rate、profit factor を都合よく使い分けていないか。
- 複数プリセット・複数条件を試した後の多重比較バイアスを無視していないか。
- 「最良結果」ではなく「再現可能な性能」を評価しているか。

2. adoption gate
- adoption gate が仕様と一致しているか。
  - roi_proxy_corrected ≥ 1.00
  - max_drawdown ≥ -0.20、複合では -0.30
  - n_bets ≥ 150
- gate 未達のものが本番候補扱いされていないか。
- gate判定が単一期間・単一偶然に過度依存していないか。

3. 再現性・監査可能性
- 使用データの期間、抽出条件、除外条件が記録されているか。
- モデル、特徴量、設定、commit hash、乱数seedが保存されているか。
- evidence / artifact の生成条件が追跡可能か。
- レポートの数値がどのコード・どのデータから出たか辿れるか。
- 途中で設定ファイルや正本docsが変わっても、過去結果を再現できるか。

4. レポート品質
- レポートが「性能が良く見える部分」だけを切り出していないか。
- 失敗したプリセット・期間・券種も記録されているか。
- 採用判断と観察判断が明確に分かれているか。

5. テスト・検証
- 採用ゲート判定のテストがあるか。
- 評価指標計算のテストがあるか。
- 最小n、drawdown、ROI境界条件のテストがあるか。

出力は Markdown ファイル `06_vanguard_evaluation_reproducibility_review.md` として作成せよ。

出力形式:

# Evaluation and Reproducibility Review

## A. 総合判定
PASS / PASS with follow-ups / FAIL

## B. Blocker / Major / Minor / Nit

## C. 評価設計レビュー表
| 項目 | 判定 | 根拠 | 懸念 | 推奨修正 |

## D. adoption gateレビュー
| 条件 | 仕様 | 実装/レポート | 判定 | 懸念 |

## E. 再現性レビュー

## F. evidence / artifact 追跡性レビュー

## G. 不足テスト

## H. 反証コマンド

## I. 次フェーズで重点確認すべき点
```

---

# 07_API・UI・運用安全性監査

## 出力ファイル

`07_vanguard_api_ui_ops_safety_review.md`

## プロンプト

```text
Vanguard の API、UI、運用安全性、フェイルセーフ、セキュリティ、可観測性、パフォーマンスを監査せよ。

目的は、予測や戦略が正しくても、本番運用・画面表示・API契約・異常時挙動によって誤購入、誤判断、事故が起こらないかを確認することである。

モード=read-only。
コード、設定、テスト、ドキュメントは変更しない。
本番DB操作、本番API操作、秘密情報の表示は行わない。

確認事項:

1. API契約
- OpenAPI / Pydantic / frontend 型の不一致がないか。
- mutation 系 API に preview_hash → commit の2段階契約が守られているか。
- strategy_mode、single_race_preset、tactic preset、portfolio params の命名・型・意味がズレていないか。
- 旧 /play / /pro ルートの残骸が仕様と矛盾していないか。

2. UI・誤認リスク
- 推奨度、信頼度、期待値、勝率、回収率が混同されていないか。
- UI上で「買うべき」と見えるが、実際は monitor_only のものがないか。
- gate未達のプリセットが本番候補のように見えないか。
- 理由コードが一般ユーザーに誤解されないか。
- リスク警告、停止理由、除外理由が表示されるか。

3. 運用安全性・フェイルセーフ
- DB接続失敗、特徴量欠損、モデル読込失敗、オッズ欠損時に買い目を出さないか。
- fallback が「安全停止」ではなく「雑な予測継続」になっていないか。
- auto_halt が本当に停止・縮小方向に働くか。
- 異常値オッズや極端なEVで過大betしないか。
- 推奨買い目の生成に失敗したとき、UI/APIが誤って正常表示しないか。

4. セキュリティ・秘密情報管理
- IPAT関連情報、ログイン情報、環境変数、DB接続情報が漏れていないか。
- GitHub、Cursor、artifact、ログにsecretが混入していないか。
- APIに認証なしで重要操作できる経路がないか。
- preview_hash → commit の二段階操作が破られていないか。
- ローカル開発用設定が本番に混入していないか。

5. 可観測性・ログ・原因追跡
- どのモデル、どのpreset、どの設定で推奨が出たかログに残るか。
- 推奨除外理由が記録されるか。
- auto_halt発動理由が追跡できるか。
- EV、pred_proba、odds、alpha、stake の中間値が確認できるか。
- 失敗時に silent failure になっていないか。

6. パフォーマンス・締切耐性
- 出走直前の推論・オッズ取得・買い目生成が締切前に完了する設計か。
- MILPがレース数・候補買い目数増加で破綻しないか。
- fallback時に時間超過しないか。
- DB query がN+1や全件scanになっていないか。
- GitHub Actions / NAS / Windows側処理の役割分担が妥当か。

出力は Markdown ファイル `07_vanguard_api_ui_ops_safety_review.md` として作成せよ。

出力形式:

# API, UI, and Operational Safety Review

## A. 総合判定
PASS / PASS with follow-ups / FAIL

## B. Blocker / Major / Minor / Nit

## C. API契約レビュー

## D. UI誤認リスクレビュー

## E. 運用安全性・フェイルセーフレビュー

## F. セキュリティレビュー

## G. 可観測性レビュー

## H. パフォーマンス・締切耐性レビュー

## I. 不足テスト

## J. 反証コマンド

## K. 次フェーズで重点確認すべき点
```

---

# 08\_テスト・CI/CD・保守性監査

## 出力ファイル

`08_vanguard_tests_cicd_maintainability_review.md`

## プロンプト

```text
Vanguard のテスト品質、CI/CD、デプロイ安全性、保守性、拡張性を監査せよ。

目的は、重要ロジックがテストで守られているか、CIが誤った変更を止められるか、将来の券種・プリセット・API変更で壊れにくいかを確認することである。

モード=read-only。
コード、設定、テスト、ドキュメントは変更しない。
長時間テストや本番DB依存テストは実行しない。必要なら「任意・要DB」と明記する。

確認事項:

1. テスト品質
- 重要ロジックがモック過多で実質検証されていない箇所を検出せよ。
- skip / xfail / weak assertion によってバグを隠していないか。
- EV、Kelly、MILP、払戻、リークガード、API契約、auto_halt、adoption gate のテストが十分か。
- 境界値テスト、異常系テスト、回帰テストがあるか。
- テスト名と検証内容が一致しているか。

2. CI/CD
- GitHub Actions等で lint / type check / unit tests / contract tests が走るか。
- CIが重要テストをskipしていないか。
- secrets、deploy key、known_hosts、環境変数の扱いが安全か。
- NAS / Windows / Linux の役割分担に対してCIが十分か。
- デプロイが失敗したとき安全側に倒れるか。

3. デプロイ安全性
- migrationやschema変更が安全にできるか。
- ロールバック方針があるか。
- 本番設定と開発設定が混ざらないか。
- deployユーザー、SSH、ポート、環境変数の扱いに問題がないか。

4. 保守性・拡張性
- 券種別ロジックがif文の塊になりすぎていないか。
- 新しい券種を追加したとき、EV、払戻、的中判定、UI、テストが一貫して追加される設計か。
- 設定値がコードにハードコードされていないか。
- presetの意味が複数箇所に重複定義されていないか。
- migrationやschema変更が安全にできるか。
- backend / frontend / docs / tests の同期が保てるか。

5. ドキュメント整合性
- docsが実装やテストと同期しているか。
- 古い導線、旧PLAY、旧API、旧presetが残っていないか。
- 開発者が次に何をすべきか分かる状態か。

出力は Markdown ファイル `08_vanguard_tests_cicd_maintainability_review.md` として作成せよ。

出力形式:

# Tests, CI/CD, and Maintainability Review

## A. 総合判定
PASS / PASS with follow-ups / FAIL

## B. Blocker / Major / Minor / Nit

## C. テスト品質レビュー
| 領域 | テスト有無 | 品質 | 懸念 | 追加すべき最小テスト |

## D. skip / xfail / weak assertion 監査

## E. CI/CDレビュー

## F. デプロイ安全性レビュー

## G. 保守性・拡張性レビュー

## H. ドキュメント整合性レビュー

## I. 反証コマンド

## J. 最小追加テストセット
優先度順に P0 / P1 / P2 で示せ。
```

---

# 09\_統合レビュー・最終判定

## 出力ファイル

`09_vanguard_integrated_final_review.md`

## プロンプト

```text
これまでに作成した各フェーズのレビュー結果 Markdown を読み、Vanguard の統合レビュー・最終判定を作成せよ。

入力として以下のレビュー結果がある前提である。

- `00_vanguard_review_package_inventory.md`
- `01_vanguard_cursor_rules_review.md`
- `02_vanguard_spec_invariants_review.md`
- `03_vanguard_data_leakage_quality_review.md`
- `04_vanguard_prediction_logic_review.md`
- `05_vanguard_betting_strategy_bankroll_review.md`
- `06_vanguard_evaluation_reproducibility_review.md`
- `07_vanguard_api_ui_ops_safety_review.md`
- `08_vanguard_tests_cicd_maintainability_review.md`

目的は、個別指摘を統合し、本番昇格可否、評価妥当性、修正優先順位、最小確認テストを明確にすることである。

モード=read-only。
コード、設定、テスト、ドキュメントは変更しない。
新規調査は必要最小限に留め、各フェーズの指摘の統合・矛盾解消・優先順位付けに集中せよ。

最終判定ルール:
- Blocker が1件でも残る場合は FAIL。
- データリーク疑いが解消できない場合は FAIL。
- 評価妥当性が崩れている場合は FAIL。
- adoption gate 未達を本番候補扱いしている場合は FAIL。
- auto_halt、資金管理、運用安全性により誤購入・過大betの危険がある場合は FAIL。
- Cursor rules が中核仕様と矛盾し、今後の誤実装を誘導する場合は FAIL。
- Major のみで、回避策と確認テストが明確なら PASS with follow-ups。
- Blocker / Major がなく、Minor / Nit のみなら PASS。

出力は Markdown ファイル `09_vanguard_integrated_final_review.md` として作成せよ。

出力形式:

# Vanguard Integrated Final Review

## A. 総合判定
PASS / PASS with follow-ups / FAIL

判定理由を短く書け。

## B. Blocker 統合一覧
| ID | 領域 | 問題名 | 根拠フェーズ | 影響 | 修正方針 | 最小確認テスト |

## C. Major 統合一覧
| ID | 領域 | 問題名 | 根拠フェーズ | 影響 | 修正方針 | 最小確認テスト |

## D. Minor / Nit 統合一覧

## E. 本番昇格可否
以下の観点ごとに PASS / FAIL / 未検証 を付け、根拠を示せ。

| 観点 | 判定 | 根拠 | 残課題 |
|---|---|---|---|
| データリーク |  |  |  |
| 仕様正本 |  |  |  |
| 勝馬予測 |  |  |  |
| 馬券購入戦略 |  |  |  |
| 資金管理 |  |  |  |
| 評価妥当性 |  |  |  |
| 再現性 |  |  |  |
| adoption gate |  |  |  |
| auto_halt |  |  |  |
| API/UI |  |  |  |
| 運用安全性 |  |  |  |
| セキュリティ |  |  |  |
| テスト品質 |  |  |  |
| CI/CD |  |  |  |
| Cursor rules |  |  |  |
| ドキュメント整合性 |  |  |  |

## F. 修正優先順位
### P0: 評価不能または本番不可を解消する修正
### P1: 本番リスクを下げる修正
### P2: 保守性・説明性を上げる修正

## G. 最小確認テストセット
P0修正後に最低限実行すべきテストを示せ。

## H. 反証コマンド集
各重大指摘を確認するためのコマンドをまとめよ。
長時間処理やDB前提のものは「任意・要DB」と明記せよ。

## I. 最も危険な論理破綻トップ10
コードスタイルではなく、競馬予測・馬券戦略・評価妥当性・資金管理を壊すものを優先せよ。

## J. 次の依頼プロンプト案
このレビュー結果をもとに、Cursor に修正計画を作らせるための短いプロンプトを示せ。
ただし、この段階では実装修正は指示しない。
```

---

## 補足: 各フェーズ結果ファイルを外部LLMに確実に作らせるための追加文

外部LLMが「ファイル作成」を忘れる場合は、各プロンプト末尾に次を追加する。

```text
重要:
回答本文だけで終わらせず、必ず指定ファイル名の Markdown ファイルを作成し、ダウンロードリンクを返せ。
ファイル作成機能がない環境では、先頭に `filename: <指定ファイル名>` と書き、続けて完全なMarkdown本文を1つのコードブロックで返せ。
```

---

## 補足: 段階的レビューの推奨運用

- Phase 01〜08 は独立レビューとして実施する。
- Phase 09 は、Phase 01〜08 の結果をすべて読ませて統合する。
- 途中で Blocker が出ても、可能なら全フェーズを実施する。
- ただし、明確なデータリーク Blocker が Phase 03 で出た場合、以後の評価系レビューでは「現時点の性能評価は無効」という前提を置く。
- 各フェーズの結果は、修正依頼ではなく、まず監査証跡として保存する。
