# Vanguard 入門カタログ

**本書**（`docs/overview/` 配下）は、Vanguard の全体像を **単独の入門文書** として読めるカタログである。  
`docs/guide/` や `docs/spec/` とは **別体系** であり、**第 1 章から第 10 章まで** このフォルダ内だけで完結する。

数値・週次手順・API 契約の **正本** は guide / spec 側にある。本書は **概念の地図** として、そこへ詳細を逃がす。

**開発姿勢（2026-06-09）**: **本番運用なし**。週次検証や Gate を経た本番昇格は **現時点では不要**。正本は [`../guide/development-posture.md`](../guide/development-posture.md)。

---

## 思想体系（Doctrine）との関係

[`docs/doctrine/`](../doctrine/) に **Vanguard 思想体系**（認識・計量・手段・規律・統合・資金の 6 巻 HTML）がある。  
本カタログはそのうち **現行実装と一致している部分** だけを、平易な日本語に **横断同期** している（2026-06 時点）。

| 思想資料（巻） | 本カタログでの主な反映先                                     |
| -------------- | ------------------------------------------------------------ |
| Vol.I 認識編   | 第 2・5 章 — 能力と市場の分離、連続性（単一能力モデル）      |
| Vol.II 計量編  | 第 8・10 章 — 採用ゲート、週次監視（翻訳採用項目はコード側） |
| Vol.III 手段編 | 第 5・6 章 — 8 券種、四段論法、戦術プリセット                |
| Vol.IV 規律編  | 第 6・8・10 章 — NO_BET、shrink、採用ゲート                  |
| Vol.V 統合編   | 第 10 章 §4 — **16 思想項目の受容地図**（実装照合の要約）    |
| Vol.VI 資金編  | 第 6 章 — ケリー法・BetTypeSpec（券種別掛け金比）            |

**読者向け:** 思想 HTML は **読まなくてよい**。本カタログだけで全体像は追える。  
**編集者向け:** 思想と実装の差分が変わったら、第 10 章 §4 と該当章を更新する。詳細正本は [`glossary.md`](../spec/glossary.md) · [`doctrine-integration-checklist.md`](../history/plans/doctrine-integration/doctrine-integration-checklist.md)。

---

## この資料の目的

**競馬・投資・機械学習に詳しくない読者**が、Vanguard を最初から最後まで追えるように書いた。

読了後に次が分かればよい。

1. **Vanguard は何のために存在するか** — 「当たる予測」だけでなく、**馬券として続けられる判断** を支援する
2. **データがどこから来て、どこへ流れるか** — レース → 予測 → 買い目 → 画面
3. **予測と馬券がなぜ分かれているか** — 勝ちそうな馬と、買う価値のある馬券は別問題
4. **ユーザーが画面で何を見ているか** — 買う／見送り、金額、戦術の意味
5. **どこまでが「今できていること」か** — 研究途中と本番利用可能の区別

---

## 読み方

**初めて読む人**は [第 1 章](01-goal-and-north-star.md) から **順に** 読む。  
各章の末尾に「次章で分かること」とリンクがある。

### 読む前に（3 語だけ）

1. **オッズ** — 当たったとき、賭け金の何倍もらえるかの目安
2. **回収率** — 100 円を長期間賭けたとき、平均いくら戻るか（100% でトントン）
3. **機械学習** — 過去レースからパターンを学び、次を数値予測する手法（本書では「学習済みモデル」と理解すればよい）

---

## 章立て

| 章       | ファイル                                                           | この章で分かること                       |
| -------- | ------------------------------------------------------------------ | ---------------------------------------- |
| 第 1 章  | [01-goal-and-north-star.md](01-goal-and-north-star.md)             | 目的（North Star）と、なぜ構成が複雑か   |
| 第 2 章  | [02-what-is-vanguard.md](02-what-is-vanguard.md)                   | やること／やらないこと、周辺システム     |
| 第 3 章  | [03-data-and-tech-stack.md](03-data-and-tech-stack.md)             | データ・技術・ファイルの置き場           |
| 第 4 章  | [04-pipeline-end-to-end.md](04-pipeline-end-to-end.md)             | レースから「買う／見送り」までの流れ     |
| 第 5 章  | [05-prediction-layers.md](05-prediction-layers.md)                 | 予測の 4 段階                            |
| 第 6 章  | [06-betting-and-money-layers.md](06-betting-and-money-layers.md)   | 馬券・資金の 4 段階                      |
| 第 7 章  | [07-two-execution-paths.md](07-two-execution-paths.md)             | ライブ予測と週次バッチ、オッズの使い分け |
| 第 8 章  | [08-evaluation-and-trust.md](08-evaluation-and-trust.md)           | 「当たる」と「儲かる」、採用条件         |
| 第 9 章  | [09-using-the-web-ui.md](09-using-the-web-ui.md)                   | Web UI の操作と表示の意味                |
| 第 10 章 | [10-safety-limits-and-roadmap.md](10-safety-limits-and-roadmap.md) | 安全装置、限界、開発の現在地             |

→ **読み始め:** [第 1 章 — システムの目的と North Star](01-goal-and-north-star.md)

---

## 本書の外（任意）

本カタログを読み終えたあと、**運用・設計の詳細** が必要なときだけ次を開く。

| 必要なこと                | 参照先（カタログ外）                                                                                                            |
| ------------------------- | ------------------------------------------------------------------------------------------------------------------------------- |
| 開発姿勢（本番運用なし）  | [`../guide/development-posture.md`](../guide/development-posture.md)                                                            |
| 開発優先キュー            | [`../guide/execution-backlog.md`](../guide/execution-backlog.md)                                                                |
| 週次運用（本番再開時）    | [`../guide/operations-guide.md`](../guide/operations-guide.md)                                                                  |
| アーキテクチャ・API       | [`../spec/system-design.md`](../spec/system-design.md) · [`../spec/api-and-data-contract.md`](../spec/api-and-data-contract.md) |
| リポジトリ全体の doc 索引 | [`../README.md`](../README.md)                                                                                                  |

---

## 用語・執筆（編集者向け）

- 本文は **日本語・である調**。カタカナ語は初出で意味を添える（執筆正本: [`.cursor/rules/overview-docs.mdc`](../../.cursor/rules/overview-docs.mdc)）
- 週次の数値・作業内容は [`../guide/execution-backlog.md`](../guide/execution-backlog.md) が優先。大きな構成変更があったときだけ本カタログも更新する
- **2026-06-11**: Phase T **U4 完走** — live 戦術 3 択（第 6・9 章）· [`phase_t_u4_lane_closure_20260611.md`](../analysis/evidence/phase_t_u4_lane_closure_20260611.md)
- **2026-06-13**: **M-10 案 A** — メタは選抜順位のみ、期待値は第 1 段階勝率（第 5 章）· [`m10_meta_ev_separation_20260613.md`](../analysis/evidence/m10_meta_ev_separation_20260613.md)
